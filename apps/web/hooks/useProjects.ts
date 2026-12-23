import { useQuery } from "@tanstack/react-query";
import { projectsApi } from "@/lib/api";
import type { Project } from "@pune-real-estate/shared";

export function useProjects(params?: {
  page?: number;
  limit?: number;
  locality?: string;
  status?: string;
  category?: string;
  minPrice?: number;
  maxPrice?: number;
  possessionYear?: number;
  sortBy?: string;
  sortOrder?: string;
}) {
  return useQuery({
    queryKey: ["projects", params],
    queryFn: () => projectsApi.getProjects(params),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useProject(id: string) {
  return useQuery({
    queryKey: ["project", id],
    queryFn: () => projectsApi.getProject(id),
    staleTime: 10 * 60 * 1000,
  });
}

export function useNearbyProjects(lat: number, lng: number, radius?: number) {
  return useQuery({
    queryKey: ["nearbyProjects", lat, lng, radius],
    queryFn: () => projectsApi.getNearbyProjects(lat, lng, radius),
    staleTime: 5 * 60 * 1000,
  });
}

export function useProjectStats() {
  return useQuery({
    queryKey: ["projectStats"],
    queryFn: () => projectsApi.getStats(),
    staleTime: 15 * 60 * 1000,
  });
}
