import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

test("P12 restore eligibility remains backend-owned and sends only bounded intent", async () => {
  const [appData, debugView, recovery] = await Promise.all([
    read("../src/hooks/useAppData.js"),
    read("../src/views/DebugView.jsx"),
    read("../src/components/ModelRecoveryActions.jsx"),
  ]);
  const restoreFlow = appData.slice(
    appData.indexOf("const requestRestoreBackup"),
    appData.indexOf("  return {", appData.indexOf("const requestRestoreBackup")),
  );
  const restoreRequest = appData.slice(
    appData.indexOf("export async function restoreBackupAndReload"),
    appData.indexOf("function clearPersistedApplicationState"),
  );
  assert.match(restoreFlow, /backup\?\.restorable/);
  assert.match(restoreFlow, /restoreBackupAndReload\(apiPost, backup\.backup_id\)/);
  assert.match(recovery, /restoreBackupAndReload\(apiPost, restore\.backup_id\)/);
  assert.match(recovery, /item\.verified && item\.restorable && item\.portable/);
  assert.match(restoreRequest, /backup_id: backupId/);
  assert.match(restoreRequest, /operation_id: crypto\.randomUUID\(\)/);
  for (const source of [restoreFlow, restoreRequest, recovery]) {
    assert.doesNotMatch(source, /allow_incomplete|actor:|(?:^|[,{]\s*)(?:table|column|sql):/im);
  }
  assert.match(debugView, /!backup\.restorable/);
});
