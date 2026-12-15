// Plain-language role guide (r4 settings.js ROLE_DESC), worded from the server's
// ROLE_CAPABILITIES. The server catalogue remains the authority for which roles exist.
export const ROLE_ORDER = ["viewer", "operator", "custodian", "technician", "administrator"];

export const ROLE_GUIDE = {
  viewer: "Can look people up and check a photo. Cannot save anything.",
  operator: "Everything a Viewer can do, and can review photos, add people and correct Events.",
  custodian: "Everything an Operator can do, and can archive, delete, merge and restore people, and create and delete backups.",
  technician: "Can look people up, make and export backups, and see technical details and the activity log. Cannot change people or Events.",
  administrator: "Can do everything, including accounts, the license, the safety copy and restoring from a backup.",
};

export function roleName(role) {
  const value = String(role || "");
  return value ? value[0].toUpperCase() + value.slice(1) : "";
}

export function sortRoles(roles = []) {
  return [...roles].sort((left, right) => {
    const a = ROLE_ORDER.indexOf(left), b = ROLE_ORDER.indexOf(right);
    return (a < 0 ? 99 : a) - (b < 0 ? 99 : b) || String(left).localeCompare(String(right));
  });
}

export function roleSummary(roles = []) {
  const names = sortRoles(roles).map(roleName).filter(Boolean);
  if (names.length < 2) return names[0] || "";
  return `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
}
