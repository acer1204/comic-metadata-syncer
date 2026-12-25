import axios from "axios";

export const api = axios.create({ baseURL: "/api" });

/** Canonical detail schema — every source conforms to this exact shape. */
export interface SourceDetail {
  source: string;
  id: string;
  url: string;
  match_score: number;
  title_cn: string;
  title_native: string;
  summary: string;
  serialization_start_date: string;
  first_volume_date: string;
  cover: string;
  platform: string;
  authors: string[];
  artists: string[];
  publisher: string;
  magazine: string;
  isbn: string;
  alt_titles: string[];
  volumes: string;
  chapters: string;
  status: string;
  tags: string[];
  rating: { score: number | null; rank: number | null; total: number | null };
  infobox: Record<string, any>;
}

export interface MetadataResult {
  query: string;
  sources: SourceDetail[];
}

export interface SettingsOut {
  bangumi_url: string;
  bangumi_token_set: boolean;
  anilist_url: string;
  fuzz_threshold: number;
  enabled_sources: string[];
}

export interface SettingsPatch {
  bangumi_url?: string;
  bangumi_token?: string;     // omit field to leave unchanged; "" to clear
  anilist_url?: string;
  fuzz_threshold?: number;
  enabled_sources?: string[];
}

export interface SourceStatus {
  name: string;
  enabled: boolean;
  ready: boolean;
  requires_key: boolean;
  nfo_crawl: boolean;
}

export const Api = {
  health: () => api.get<{ status: string }>("/health").then(r => r.data),
  version: () => api.get<{ name: string; version: string }>("/version").then(r => r.data),
  sources: () => api.get<SourceStatus[]>("/sources").then(r => r.data),
  metadata: (q: string, source: "all" | "bangumi" | "anilist" = "all") =>
    api.get<MetadataResult>("/metadata", { params: { q, source } }).then(r => r.data),
  getSettings: () => api.get<SettingsOut>("/settings").then(r => r.data),
  updateSettings: (patch: SettingsPatch) =>
    api.put<SettingsOut>("/settings", patch).then(r => r.data),
};
