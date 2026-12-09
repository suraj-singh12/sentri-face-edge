"""Issue #122 A2: Recent sightings show the Person's own Sighting Note for each Event."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sentriface.merge_service import IdentityMergeService
from sentriface.storage.sqlite_store import SQLiteIdentityStore
from tests import test_identity_corrections as correction_helpers


class RecentSightingNotesTest(unittest.TestCase):
    _pending = correction_helpers.IdentityCorrectionTest._pending

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = SQLiteIdentityStore(Path(self.temp.name) / "identity.db", embedding_dim=2)
        self.store.initialize()
        self.a, self.b, self.c = [self.store.create_person(name) for name in ("Ana", "Ben", "Cleo")]

    def event(self, review_id, decisions, *, event_note=""):
        """Finalize one Event. `decisions` maps each face to (person, sighting note, mentioned ids)."""
        faces = []
        for index, _ in enumerate(decisions):
            pending_id = f"{review_id}-pending-{index}"
            self._pending(self.store, pending_id, (1.0 - index * 0.3, index * 0.3))
            faces.append({"face_id": f"face-{index}", "staged_face_type": "PENDING_ADDITION", "staged_face_id": pending_id})
        self.store.create_photo_review(review_id, f"{review_id}.jpg", faces, media_path=f"/managed/{review_id}-pending-0.jpg")
        for index, (person, note, mentions) in enumerate(decisions):
            self.store.set_photo_review_face_decision(
                review_id, f"face-{index}", "ACCEPT_EXISTING_PERSON", person_id=person.person_id,
                notes=note, mentioned_person_ids=list(mentions),
                recognition_detail={"image_id": f"{review_id}-{index}", "event_notes": event_note},
            )
        return self.store.complete_photo_review(review_id, f"{review_id}-complete")["observation_id"]

    def contents(self, person, observation_ids):
        notes = self.store.list_person_sighting_notes(person.person_id, observation_ids)
        return {observation_id: [item["content"] for item in items] for observation_id, items in notes.items()}

    def test_each_person_receives_only_their_own_note_and_never_event_or_profile_notes(self):
        self.store.update_person_notes(self.a.person_id, "Profile note about Ana", "", "Fixture", "profile-note", [])
        first = self.event("first", [(self.a, "Ana held the door. @Cleo watched.", [self.c.person_id]), (self.b, "Ben waited outside.", [])],
                           event_note="General Event note")
        second = self.event("second", [(self.a, "", []), (self.b, "Ben left early.", [])])
        self.assertEqual(self.contents(self.a, [first, second]), {first: ["Ana held the door. @Cleo watched."], second: []})
        self.assertEqual(self.contents(self.b, [first, second]), {first: ["Ben waited outside."], second: ["Ben left early."]})
        # The selected mention keeps its structured target.
        note, = self.store.list_person_sighting_notes(self.a.person_id, [first])[first]
        self.assertEqual([mention["person_id"] for mention in note["mentions"]], [self.c.person_id])

    def test_a_corrected_face_takes_its_note_to_the_corrected_person(self):
        observation_id = self.event("corrected", [(self.a, "Seen by the gate.", []), (self.b, "", [])])
        revision = self.store.get_encounter_read(observation_id)["revision"]
        self.store.correct_encounter(observation_id, "reassign-a", expected_revision=revision,
                                     participant_correction={"action": "REASSIGN", "person_id": self.a.person_id, "to_person_id": self.c.person_id},
                                     relations=[{"first_person_id": self.b.person_id, "second_person_id": self.c.person_id, "disposition": "INCLUDE"}])
        self.assertEqual(self.contents(self.c, [observation_id]), {observation_id: ["Seen by the gate."]})
        self.assertEqual(self.contents(self.a, [observation_id]), {observation_id: []})
        # The Event page shows the same owner.
        event_notes = self.store.get_encounter_read(observation_id)["sighting_notes"]
        self.assertEqual([(item["person_id"], item["content"]) for item in event_notes], [(self.c.person_id, "Seen by the gate.")])

    def test_merged_identity_resolves_to_the_survivor(self):
        observation_id = self.event("merged", [(self.a, "Carried a folder.", []), (self.b, "", [])])
        IdentityMergeService(self.store).execute(self.a.person_id, self.c.person_id, "merge-a-into-c")
        self.assertEqual(self.contents(self.c, [observation_id]), {observation_id: ["Carried a folder."]})
        # Reading through the merged source resolves to the same canonical identity.
        self.assertEqual(self.contents(self.a, [observation_id]), {observation_id: ["Carried a folder."]})

    def test_the_read_is_bounded_to_the_recent_rows(self):
        ids = [self.event(f"bounded-{index}", [(self.a, f"Note {index}", [])]) for index in range(5)]
        notes = self.store.list_person_sighting_notes(self.a.person_id, ids + ids)
        self.assertEqual(list(notes), ids[:self.store.RECENT_SIGHTING_NOTE_LIMIT])


if __name__ == "__main__":
    unittest.main()
