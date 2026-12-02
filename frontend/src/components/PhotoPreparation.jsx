import { Button, Group, Stack, Text } from "@mantine/core";

export function PhotoPreparation({ progress, onCancel }) {
  const { phase, status, totalFiles, uploadedFiles, imagesScanned, totalImages } = progress || {};
  let description = "Reading the selected photos…";
  let value;
  let maximum;
  if (phase === "uploading" && totalFiles > 0) {
    value = uploadedFiles || 0;
    maximum = totalFiles;
    description = `${value} of ${maximum} photos uploaded`;
  } else if (phase === "detecting" && totalImages > 0) {
    value = imagesScanned || 0;
    maximum = totalImages;
    description = `${value} of ${maximum} photos read`;
  } else if (phase === "matching") description = "Comparing faces with People…";
  else if (phase === "clustering") description = "Grouping faces that appear more than once…";
  else if (phase === "preparing") description = "Preparing the review…";
  if (status === "cancelling") description = "Cancelling preparation…";
  return <Stack gap="sm">
    <progress className="review-indeterminate" aria-label="Preparing photos" max={maximum} value={value} />
    <Text size="sm" c="dimmed" role="status">{description}</Text>
    <Group justify="flex-end"><Button variant="default" disabled={status !== "running"} onClick={onCancel}>Cancel processing</Button></Group>
  </Stack>;
}
