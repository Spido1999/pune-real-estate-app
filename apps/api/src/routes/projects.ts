import express from "express";
import { PrismaClient } from "@prisma/client";
import { fetchAndSyncProjects, getProjectStats } from "../services/projectSync.js";
import type { ProjectFilter } from "@pune-real-estate/shared";

const router = express.Router();
const prisma = new PrismaClient();

// GET all projects with filters and pagination
router.get("/", async (req, res) => {
  try {
    const {
      page = 1,
      limit = 20,
      locality,
      status,
      category,
      minPrice,
      maxPrice,
      possessionYear,
      sortBy = "newest",
      sortOrder = "desc",
    } = req.query;

    const pageNum = Math.max(1, parseInt(String(page)));
    const limitNum = Math.min(100, Math.max(1, parseInt(String(limit))));
    const skip = (pageNum - 1) * limitNum;

    const whereClause: any = {};

    if (locality) {
      whereClause.locality = {
        contains: String(locality),
        mode: "insensitive",
      };
    }

    if (status) {
      whereClause.status = String(status);
    }

    if (category) {
      whereClause.category = String(category);
    }

    if (minPrice || maxPrice) {
      whereClause.minPrice = {};
      if (minPrice) whereClause.minPrice.gte = BigInt(String(minPrice));
      if (maxPrice) whereClause.minPrice.lte = BigInt(String(maxPrice));
    }

    if (possessionYear) {
      const year = parseInt(String(possessionYear));
      const startDate = new Date(`${year}-01-01`);
      const endDate = new Date(`${year}-12-31`);
      whereClause.completionDate = {
        gte: startDate,
        lte: endDate,
      };
    }

    const orderBy: any = {};
    switch (sortBy) {
      case "price":
        orderBy.minPrice = sortOrder === "asc" ? "asc" : "desc";
        break;
      case "completion":
        orderBy.completionDate = sortOrder === "asc" ? "asc" : "desc";
        break;
      case "newest":
      default:
        orderBy.createdAt = sortOrder === "asc" ? "asc" : "desc";
    }

    const [projects, total] = await Promise.all([
      prisma.project.findMany({
        where: whereClause,
        orderBy,
        skip,
        take: limitNum,
      }),
      prisma.project.count({ where: whereClause }),
    ]);

    res.json({
      success: true,
      data: projects,
      pagination: {
        page: pageNum,
        limit: limitNum,
        total,
        totalPages: Math.ceil(total / limitNum),
      },
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    console.error("Error fetching projects:", error);
    res.status(500).json({
      success: false,
      error: "Failed to fetch projects",
      timestamp: new Date().toISOString(),
    });
  }
});

// GET single project by ID
router.get("/:id", async (req, res) => {
  try {
    const project = await prisma.project.findUnique({
      where: { id: req.params.id },
    });

    if (!project) {
      return res.status(404).json({
        success: false,
        error: "Project not found",
        timestamp: new Date().toISOString(),
      });
    }

    res.json({
      success: true,
      data: project,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: "Failed to fetch project",
      timestamp: new Date().toISOString(),
    });
  }
});

// GET projects by RERA number
router.get("/rera/:reraNumber", async (req, res) => {
  try {
    const project = await prisma.project.findUnique({
      where: { reraNumber: req.params.reraNumber },
    });

    if (!project) {
      return res.status(404).json({
        success: false,
        error: "Project not found",
        timestamp: new Date().toISOString(),
      });
    }

    res.json({
      success: true,
      data: project,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: "Failed to fetch project",
      timestamp: new Date().toISOString(),
    });
  }
});

// GET projects by proximity (location-based search)
router.get("/nearby/:lat/:lng", async (req, res) => {
  try {
    const { lat, lng } = req.params;
    const { radius = 5000 } = req.query; // radius in meters

    const latNum = parseFloat(lat);
    const lngNum = parseFloat(lng);
    const radiusKm = parseInt(String(radius)) / 1000;

    // Approximate: 1 degree ~ 111 km
    const latOffset = radiusKm / 111;
    const lngOffset = radiusKm / (111 * Math.cos((latNum * Math.PI) / 180));

    const projects = await prisma.project.findMany({
      where: {
        lat: {
          gte: latNum - latOffset,
          lte: latNum + latOffset,
        },
        lng: {
          gte: lngNum - lngOffset,
          lte: lngNum + lngOffset,
        },
      },
      take: 50,
    });

    res.json({
      success: true,
      data: projects,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: "Failed to fetch nearby projects",
      timestamp: new Date().toISOString(),
    });
  }
});

// GET project statistics
router.get("/stats/overview", async (req, res) => {
  try {
    const stats = await getProjectStats();
    res.json({
      success: true,
      data: stats,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: "Failed to fetch statistics",
      timestamp: new Date().toISOString(),
    });
  }
});

// POST trigger sync (admin only - in production add auth)
router.post("/sync", async (req, res) => {
  try {
    const { district = "pune", limit = 100 } = req.body;

    const result = await fetchAndSyncProjects(district, limit);

    res.json({
      success: true,
      data: result,
      message: `Synced projects for ${district}`,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error instanceof Error ? error.message : "Sync failed",
      timestamp: new Date().toISOString(),
    });
  }
});

export default router;
