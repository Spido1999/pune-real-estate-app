import axios from "axios";
import { PrismaClient } from "@prisma/client";
import type { Project } from "@pune-real-estate/shared";

const prisma = new PrismaClient();
const REALE_IN_API = "https://reale.in/api/v1";

interface RealeInProject {
  state_code: string;
  reg_no: string;
  name: string;
  slug: string;
  url: string;
  source_url: string;
  promoter_name: string;
  project_type: string;
  status: string;
  district: string;
  locality: string;
  address: string;
  pincode: string;
  lat: number;
  lng: number;
  land_area_sqm: number;
  total_units: number;
  total_towers: number;
  registration_date: string;
  start_date: string;
  completion_date: string;
  extended_completion_date: string;
  details: Record<string, any>;
}

async function categorizeProject(project: RealeInProject): Promise<string> {
  const now = new Date();
  const startDate = new Date(project.start_date);
  const completionDate = project.extended_completion_date
    ? new Date(project.extended_completion_date)
    : new Date(project.completion_date);

  if (project.status === "completed") {
    return "ready_possession";
  }

  // Within 30 days = new launch
  if (startDate <= now && startDate >= new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000)) {
    return "new_launch";
  }

  // 30 to 90 days in future = coming launch
  if (startDate > now && startDate <= new Date(now.getTime() + 90 * 24 * 60 * 60 * 1000)) {
    return "coming_launch";
  }

  if (startDate < now && completionDate > now) {
    return "under_construction";
  }

  return "unknown";
}

export async function fetchAndSyncProjects(district: string = "pune", limit: number = 100) {
  console.log(`📡 Fetching projects for ${district}...`);

  try {
    const response = await axios.get(
      `${REALE_IN_API}/projects?state=MH&district=${district.toLowerCase()}&type=residential&sort=newest`,
      {
        timeout: 10000,
        headers: { "User-Agent": "PuneRealEstateApp/1.0" },
      }
    );

    const projects = response.data.projects || [];
    console.log(`✅ Fetched ${projects.length} projects`);

    let added = 0;
    let updated = 0;

    for (const project of projects.slice(0, limit)) {
      const category = await categorizeProject(project);

      const projectData = {
        reraNumber: project.reg_no,
        name: project.name,
        builderName: project.promoter_name,
        status: project.status,
        category,
        type: project.project_type || "residential",
        address: project.address,
        area: project.locality,
        locality: project.locality,
        pincode: project.pincode,
        lat: project.lat,
        lng: project.lng,
        district: project.district,
        completionDate: project.completion_date ? new Date(project.completion_date) : null,
        extendedCompletionDate: project.extended_completion_date
          ? new Date(project.extended_completion_date)
          : null,
        totalUnits: project.total_units,
        availableUnits: Math.max(0, project.total_units - (project.details?.units_sold || 0)),
        soldUnits: project.details?.units_sold,
        configurations: project.details?.configurations ? JSON.stringify(project.details.configurations) : null,
        landAreaSqm: project.land_area_sqm,
        totalTowers: project.total_towers,
        registrationDate: project.registration_date ? new Date(project.registration_date) : null,
        startDate: project.start_date ? new Date(project.start_date) : null,
        source: "reale.in" as const,
        sourceUrl: project.source_url,
        details: project.details ? JSON.stringify(project.details) : null,
        syncedAt: new Date(),
      };

      try {
        const existing = await prisma.project.findUnique({
          where: { reraNumber: project.reg_no },
        });

        if (existing) {
          await prisma.project.update({
            where: { reraNumber: project.reg_no },
            data: projectData,
          });
          updated++;
        } else {
          await prisma.project.create({
            data: projectData,
          });
          added++;
        }
      } catch (err) {
        console.error(`Error syncing project ${project.reg_no}:`, err);
      }
    }

    // Log sync
    await prisma.syncLog.create({
      data: {
        source: "reale.in",
        status: "success",
        projectsAdded: added,
        projectsUpdated: updated,
        startedAt: new Date(),
        completedAt: new Date(),
      },
    });

    console.log(`✅ Sync complete: ${added} added, ${updated} updated`);
    return { added, updated };
  } catch (error) {
    console.error("❌ Sync failed:", error);

    await prisma.syncLog.create({
      data: {
        source: "reale.in",
        status: "failed",
        projectsAdded: 0,
        projectsUpdated: 0,
        error: error instanceof Error ? error.message : String(error),
        startedAt: new Date(),
        completedAt: new Date(),
      },
    });

    throw error;
  }
}

export async function getProjectStats() {
  const total = await prisma.project.count();
  const byStatus = await prisma.project.groupBy({
    by: ["status"],
    _count: true,
  });
  const byCategory = await prisma.project.groupBy({
    by: ["category"],
    _count: true,
  });
  const byDistrict = await prisma.project.groupBy({
    by: ["district"],
    _count: true,
  });

  return { total, byStatus, byCategory, byDistrict };
}
