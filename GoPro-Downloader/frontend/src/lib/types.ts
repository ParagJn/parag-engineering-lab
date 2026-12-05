export type Mode = "local" | "gdrive";
export type FileStatus = "pending" | "downloading" | "retrying" | "done" | "skipped" | "failed" | "cancelled";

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
}

export interface TransferProgress {
  running: boolean;
  finished: boolean;
  folder: string;
  message: string;
  cancel: boolean;
  mode: Mode;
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
  volumes: string[];
  gdrive: DriveState;
  defaultWorkers: number;
  maxWorkers: number;
}
