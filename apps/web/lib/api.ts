import axios, { AxiosInstance } from "axios";
import type { Project, PaginatedResponse } from "@pune-real-estate/shared";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:3001/api";

const apiClient: AxiosInstance = axios.create({
  baseURL: API_URL,
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

export const projectsApi = {
  async getProjects(params?: {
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
    const response = await apiClient.get<PaginatedResponse<Project>>("/projects", { params });
    return response.data;
  },

  async getProject(id: string) {
    const response = await apiClient.get<{ success: boolean; data: Project }>(`/projects/${id}`);
    return response.data.data;
  },

  async getProjectByRera(reraNumber: string) {
    const response = await apiClient.get<{ success: boolean; data: Project }>(
      `/projects/rera/${reraNumber}`
    );
    return response.data.data;
  },

  async getNearbyProjects(lat: number, lng: number, radius?: number) {
    const response = await apiClient.get<{
      success: boolean;
      data: Project[];
    }>(`/projects/nearby/${lat}/${lng}`, { params: { radius } });
    return response.data.data;
  },

  async getStats() {
    const response = await apiClient.get<{
      success: boolean;
      data: any;
    }>("/projects/stats/overview");
    return response.data.data;
  },

  async triggerSync(district: string = "pune") {
    const response = await apiClient.post<{
      success: boolean;
      data: { added: number; updated: number };
    }>("/projects/sync", { district });
    return response.data;
  },
};

export default apiClient;
