"use client";

import React from "react";
import type { Project } from "@pune-real-estate/shared";
import Link from "next/link";

interface ProjectCardProps {
  project: Project;
}

export default function ProjectCard({ project }: ProjectCardProps) {
  const categoryBadges: Record<string, string> = {
    new_launch: "🆕 New Launch",
    coming_launch: "⏳ Coming Soon",
    under_construction: "🏗️ Under Construction",
    ready_possession: "✅ Ready Possession",
  };

  const categoryStyles: Record<string, string> = {
    new_launch: "badge-new-launch",
    coming_launch: "badge-coming-launch",
    under_construction: "badge-under-construction",
    ready_possession: "badge-ready-possession",
  };

  return (
    <Link href={`/projects/${project.id}`}>
      <div className="project-card overflow-hidden cursor-pointer">
        {/* Image placeholder */}
        <div className="h-48 w-full bg-gradient-to-br from-gray-200 to-gray-300 flex items-center justify-center">
          <span className="text-4xl">🏢</span>
        </div>

        <div className="p-4">
          {/* Category Badge */}
          {project.category && (
            <div className={`badge ${categoryStyles[project.category] || "badge-new-launch"} mb-2`}>
              {categoryBadges[project.category] || "Project"}
            </div>
          )}

          {/* Project Name */}
          <h3 className="text-lg font-semibold text-gray-900 line-clamp-2 mb-1">{project.name}</h3>

          {/* Builder */}
          <p className="text-sm text-gray-600 mb-3">{project.builderName}</p>

          {/* Location */}
          <div className="flex items-center gap-2 text-sm text-gray-700 mb-3">
            <span>📍</span>
            <span className="line-clamp-1">{project.location.locality}</span>
          </div>

          {/* Units Info */}
          <div className="mb-3 text-sm">
            <p className="text-gray-700">
              <span className="font-semibold">{project.units.total}</span> Units
              {project.units.available > 0 && (
                <span className="text-green-600 ml-2">
                  ({project.units.available} available)
                </span>
              )}
            </p>
          </div>

          {/* Possession Date */}
          {project.possession.completionDate && (
            <div className="mb-3 text-sm text-gray-700">
              <span className="font-semibold">Possession:</span>{" "}
              {new Date(project.possession.completionDate).toLocaleDateString("en-IN", {
                month: "short",
                year: "numeric",
              })}
            </div>
          )}

          {/* Price Range */}
          {project.pricing && (project.pricing.minPrice || project.pricing.maxPrice) && (
            <div className="pt-3 border-t border-gray-200">
              <p className="text-sm font-semibold text-primary-600">
                {project.pricing.minPrice && `₹${(project.pricing.minPrice / 10000000).toFixed(1)}Cr`}
                {project.pricing.minPrice && project.pricing.maxPrice && " - "}
                {project.pricing.maxPrice && `₹${(project.pricing.maxPrice / 10000000).toFixed(1)}Cr`}
              </p>
            </div>
          )}

          {/* RERA Number */}
          <div className="mt-3 pt-3 border-t border-gray-200 text-xs text-gray-500">
            RERA: {project.reraNumber}
          </div>
        </div>
      </div>
    </Link>
  );
}
