"use client";

import React, { useState, useMemo } from "react";
import { useSearchParams } from "next/navigation";
import ProjectCard from "@/components/ProjectCard";
import FilterBar from "@/components/FilterBar";
import { useProjects } from "@/hooks/useProjects";

export default function ProjectsPage() {
  const searchParams = useSearchParams();
  const [filters, setFilters] = useState({
    locality: searchParams.get("locality") || "",
    category: searchParams.get("category") || "",
    minPrice: searchParams.get("minPrice") || "",
    maxPrice: searchParams.get("maxPrice") || "",
    sortBy: searchParams.get("sortBy") || "newest",
  });
  const [page, setPage] = useState(1);

  const queryParams = useMemo(() => {
    const params: any = { page, limit: 20, sortBy: filters.sortBy };
    if (filters.locality) params.locality = filters.locality;
    if (filters.category) params.category = filters.category;
    if (filters.minPrice) params.minPrice = parseInt(filters.minPrice) * 10000000;
    if (filters.maxPrice) params.maxPrice = parseInt(filters.maxPrice) * 10000000;
    return params;
  }, [page, filters]);

  const { data, isLoading, error } = useProjects(queryParams);

  const handleFilterChange = (newFilters: any) => {
    setFilters(newFilters);
    setPage(1);
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Real Estate Projects</h1>
        <p className="mt-2 text-gray-600">
          Showing {data?.pagination.total || 0} projects across Pune
        </p>
      </div>

      <FilterBar onFilterChange={handleFilterChange} />

      {isLoading ? (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="project-card h-80 animate-pulse" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-center">
          <p className="text-red-800">Failed to load projects. Please try again.</p>
        </div>
      ) : data && data.data.length > 0 ? (
        <>
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
            {data.data.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>

          <div className="flex flex-col items-center gap-4 py-8">
            <div className="text-sm text-gray-600">
              Page {data.pagination.page} of {data.pagination.totalPages}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page === 1}
                className="rounded-lg border border-gray-300 px-4 py-2 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
              >
                Previous
              </button>
              <button
                onClick={() =>
                  setPage(Math.min(data.pagination.totalPages, page + 1))
                }
                disabled={page === data.pagination.totalPages}
                className="rounded-lg border border-gray-300 px-4 py-2 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
              >
                Next
              </button>
            </div>
          </div>
        </>
      ) : (
        <div className="rounded-lg border border-gray-200 bg-white p-12 text-center">
          <p className="text-gray-600">No projects found matching your filters.</p>
        </div>
      )}
    </div>
  );
}
