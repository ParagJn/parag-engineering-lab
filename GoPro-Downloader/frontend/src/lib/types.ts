export type Mode = "local" | "gdrive";
export type Source = "gopro" | "upload";
export type Policy = "skip" | "replace";
export type FileStatus = "pending" | "downloading" | "checking" | "retrying" | "done" | "skipped" | "failed" | "cancelled";

export interface Video {
  id: string;
  filename: string;
  size: number;
  time: string;
}

export interface FileState {
  id: string;
  name: string;
  status: FileStatus;
  bytes: number;
  total: number;
  speed: number;
  error: string;
  verified: boolean;
  check?: "size" | "md5";
}

export interface Totals {
  count: number;
  bytes: number;
  got: number;
  done: number;
  skipped?: number;
  verified: number;
  failed: number;
  active: number;
  pending: number;
  speed: number;
}

export interface TransferProgress {
  running: boolean;
  finished: boolean;
  folder: string;
  message: string;
  cancel: boolean;
  mode: Mode;
  kind: Source;
  phase?: string;
  totals?: Totals;
  hiddenRows?: number;
  files: FileState[];
}

export interface DriveState {
  hasClient: boolean;
  connected: boolean;
}

export interface Info {
  version: string;
  defaultDest: string;
  defaultDriveDest: string;
  defaultUploadDest?: string;
  volumes: string[];
  gdrive: DriveState;
  defaultWorkers: number;
  maxWorkers: number;
  home?: string;
  canPick?: boolean;
  maxUploadFiles?: number;
}

export interface ScanRoot {
  path: string;
  name: string;
  dir: boolean;
  files: number;
  bytes: number;
}

export interface ScanResult {
  roots: ScanRoot[];
  skipped: Record<string, number>;
  folders: number;
  bytes: number;
  count: number;
  truncated: boolean;
  sample: { rel: string; size: number }[];
}
