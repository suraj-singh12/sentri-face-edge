export const PROFILE_BROWSE_MODES = [
  { value: "biometric", label: "Biometric Available Profiles" },
  { value: "no_face", label: "No Biometric Profiles" },
];

export function browsePeopleCandidates(rankedPeople, allPeople, mode) {
  if (mode === "no_face") {
    return (allPeople || [])
      .filter((person) => person.lifecycle_status === "ACTIVE" && person.biometric_status === "NO_FACE")
      .sort((left, right) => left.name.localeCompare(right.name) || left.person_id.localeCompare(right.person_id));
  }
  return (rankedPeople || []).filter((person) => person.biometric_status === "ENROLLED");
}

export function inspectionPeople(people, suggestions) {
  const matches = new Map(suggestions.map((match, index) => [match.person_id, { ...match, rank: index + 1 }]));
  return people.filter(person => person.lifecycle_status === "ACTIVE")
    .map(person => ({ ...person, match: matches.get(person.person_id) }))
    .sort((a, b) => (a.match?.rank ?? Infinity) - (b.match?.rank ?? Infinity) || a.name.localeCompare(b.name));
}
