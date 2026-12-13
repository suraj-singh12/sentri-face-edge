const recoveryStatus = {
  usable: "Usable recovery copy available",
  unconfirmed: "Backup present. Recoverability is unconfirmed.",
  "verification-failed": "Recovery verification failed",
  "destination-unavailable": "Safety Copy drive unavailable",
  "no-proven-copy": "No proven usable recovery copy",
};

export function recoveryStatusText(state) {
  return recoveryStatus[state] || recoveryStatus["no-proven-copy"];
}

export function recoveryAttentionText(state) {
  if (state === "verification-pending") return "Checking your new Safety Copy.";
  if (state === "cleanup-paused") return "Automatic cleanup paused for safety.";
  if (state === "storage-pressure") return "Free space is too low for safe backup verification.";
  if (state === "file-too-large") return "This backup is over 4 GB, too large for a FAT32 drive. Use an exFAT or NTFS drive.";
  if (state === "verification-failed") return "The latest recovery verification failed.";
  return "";
}
