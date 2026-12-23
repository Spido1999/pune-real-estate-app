// Project Types
export enum ProjectStatus {
  REGISTERED = "registered",
  COMPLETED = "completed",
  LAPSED = "lapsed",
  REVOKED = "revoked",
  WITHDRAWN = "withdrawn",
  UNKNOWN = "unknown",
}

export enum ProjectCategory {
  NEW_LAUNCH = "new_launch",
  COMING_LAUNCH = "coming_launch",
  UNDER_CONSTRUCTION = "under_construction",
  READY_POSSESSION = "ready_possession",
}

export enum ProjectType {
  RESIDENTIAL = "residential",
  COMMERCIAL = "commercial",
  MIXED = "mixed",
  PLOTTED = "plotted",
  OTHER = "other",
}

export interface Location {
  address: string;
  area: string;
  locality: string;
  pincode: string;
  lat: number;
  lng: number;
  district: string;
  tehsil?: string;
}

export interface PossessionDates {
  completionDate?: string;
  extendedCompletionDate?: string;
  possessionBy?: string;
}

export interface Units {
  total: number;
  available: number;
  sold?: number;
  configurations?: Record<string, number>;
}

export interface Pricing {
  minPrice?: number;
  maxPrice?: number;
  pricePerSqft?: number;
  currency?: string;
}

export interface Project {
  id: string;
  reraNumber: string;
  name: string;
  builderName: string;
  status: ProjectStatus;
  category?: ProjectCategory;
  type?: ProjectType;
  location: Location;
  possession: PossessionDates;
  units: Units;
  pricing?: Pricing;
  landAreaSqm?: number;
  totalTowers?: number;
  registrationDate?: string;
  startDate?: string;
  completionDate?: string;
  extendedCompletionDate?: string;
  details?: Record<string, any>;
  documents?: {
    registrationCert?: string;
    layoutPlan?: string;
    otherDocs?: Record<string, string>;
  };
  imageUrl?: string;
  images?: string[];
  source: "reale.in" | "maharera" | "other";
  sourceUrl?: string;
  syncedAt: Date;
  createdAt: Date;
  updatedAt: Date;
}

export interface ProjectFilter {
  areas?: string[];
  localities?: string[];
  status?: ProjectStatus[];
  category?: ProjectCategory[];
  priceRange?: [number, number];
  possessionYear?: number;
  configurations?: string[];
  type?: ProjectType;
}

export interface ProjectSortOptions {
  field: "newest" | "completion" | "price" | "name";
  order: "asc" | "desc";
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
  timestamp: string;
}

export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
  timestamp: string;
}

export interface User {
  id: string;
  email: string;
  name?: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface SavedProject {
  userId: string;
  projectId: string;
  savedAt: Date;
}
