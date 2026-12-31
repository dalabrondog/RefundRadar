import { api } from "../lib/api";
export interface StorageStatus {
  mode: "firestore" | "memory" | "cloud";
  available: boolean;
  project: string | null;
  endpoint: string | null;
  workspace: string | null;
  persistence: "emulator_export" | "process_memory" | "cloud";
  message: string;
}
export const storageService = {
  status: (signal?: AbortSignal) => api.get<StorageStatus>("/storage", signal),
};
