"""Seed a disposable development authority with the fictional frozen r4 data."""

from __future__ import annotations

import json
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from shutil import copyfile

import cv2

from sentriface.models import DetectedFace, FaceBox, InitFace, QualityReport, QualityStatus


def read_frozen_data(prototype: Path) -> dict:
    source = (prototype / "js" / "data.js").read_text(encoding="utf-8")
    declaration = "window.SF_DATA = "
    if "portraits are synthetic" not in source or declaration not in source:
        raise ValueError("Expected the synthetic frozen r4 fixture")
    return json.loads(source.split(declaration, 1)[1].strip().removesuffix(";"))


def copy_portrait(prototype, root, person):
    source = prototype / "assets" / "img" / person["photo"]
    target = root / f"portrait-{person['id']}{source.suffix}"
    copyfile(source, target)
    return target


def synthetic_vector(dimension, slot):
    return tuple(float(index == slot) for index in range(dimension))


def finalize_event(store, root, prototype, event, people, vectors, aliases):
    def canonical(person_id):
        return aliases.get(person_id, person_id)

    members = {canonical(member["p"]): member for member in event["members"]
               if canonical(member["p"]) in people and not member.get("removed")}
    if not members:
        return None

    image = cv2.imread(str(prototype / "assets" / "img" / event["img"]))
    if image is None:
        raise ValueError(f"Missing frozen synthetic image for {event['id']}")
    # Distinct simulated Events can reuse a prototype picture. Give their actual
    # input files distinct content before invoking the normal duplicate check.
    image[0, 0] = list(sha256(event["id"].encode()).digest()[:3])
    image_path = root / f"event-{event['id']}.png"
    if not cv2.imwrite(str(image_path), image):
        raise OSError(f"Could not create synthetic image for {event['id']}")
    height, width = image.shape[:2]
    session = store.create_init_session(str(root))
    store.save_init_session_media(session.session_id, [str(image_path)])
    faces = []
    for index, person_id in enumerate(members):
        box_width = width // len(members)
        faces.append(InitFace(
            init_face_id=f"{session.session_id}-{index}", session_id=session.session_id,
            group_id=f"face-{index}", source_image=str(image_path),
            face=DetectedFace(FaceBox(index * box_width, 0, box_width, height, .9), .9),
            vector=vectors[person_id], quality=QualityReport(QualityStatus.GOOD, .9),
        ))
    store.save_init_faces(faces)
    media_ids = [row["media_id"] for row in store.list_init_session_media(session.session_id)]
    review = store.plan_init_session_encounters(session.session_id, [media_ids])[0]["review_id"]
    store.save_encounter_review_event(review, {
        "event_occasion": event["title"], "place_seen": event.get("place") or "",
        "date": event["date"], "time_precision": "unknown", "event_notes": event.get("notes") or "",
        "event_context": {"Public / group": "public", "Ordinary / small": "ordinary"}.get(event.get("context"), "unknown"),
    })
    for person_id, face in zip(members, faces, strict=True):
        member = members[person_id]
        mentions = [people[target].person_id for target in dict.fromkeys(map(canonical, member.get("mentions") or []))
                    if target in people and target != person_id]
        store.set_photo_review_face_decision(
            review, face.init_face_id, "ACCEPT_EXISTING_PERSON", person_id=people[person_id].person_id,
            notes=member.get("note") or "", mentioned_person_ids=mentions,
            # As in the review form, a decision carries its sighting detail, so r4 member notes become
            # Sighting Notes on this Event rather than profile notes.
            recognition_detail={"date": event["date"], "time_precision": "unknown"},
        )
    excluded = {frozenset((canonical(first), canonical(second))) for first, second in event.get("excluded", [])}
    dispositions = {frozenset(f"person:{people[key].person_id}" for key in (first, second)):
                    "EXCLUDE" if frozenset((first, second)) in excluded else "INCLUDE"
                    for first, second in combinations(members, 2)}
    for pair in store.complete_encounter_identity_review(review)["relation_candidates"]:
        first, second = pair["first_ref"], pair["second_ref"]
        store.set_encounter_relation_decision(review, first, second, dispositions[frozenset((first, second))])
    return store.complete_photo_review(review, f"m8-fixture-event-{event['id']}")["observation_id"]


def seed_frozen_fixture(server, root: Path, prototype: Path):
    data = read_frozen_data(prototype)
    store = server.engine.store
    people, vectors, events = {}, {}, {}
    aliases = {person["id"]: person["mergedInto"] for person in data["people"] if person.get("mergedInto")}
    for index, source in enumerate(data["people"]):
        key = source["id"]
        if key in aliases or source["state"] == "bin":
            continue
        person = store.create_person(source["name"], {
            "rank": source["role"], "country": source["country"], "importance": {"important": "Important", "watch": "Suspicious", "regular": "Regular"}.get(source.get("tag", ""), "Regular"),
        })
        people[key] = person
        vectors[key] = synthetic_vector(server.config.embedding_dim, index)
        if source.get("photo"):
            portrait = copy_portrait(prototype, root, source)
            record = store.add_embedding(person.person_id, vectors[key], .9, source_image=str(portrait))
            store.update_person_preferences(person.person_id, f"m8-fixture-preferences-{key}",
                                            favorite=source.get("fav"), representative_embedding_id=record.embedding_id)

    for source in data["people"]:
        note = source.get("note")
        if source["id"] in people and note and note.get("text"):
            mentioned = aliases.get(note.get("mention"), note.get("mention"))
            targets = [people[mentioned].person_id] if mentioned in people and mentioned != source["id"] else []
            store.update_person_notes(
                people[source["id"]].person_id, note["text"], "", "Synthetic fixture",
                f"m8-fixture-note-{source['id']}", mentioned_person_ids=targets,
            )
    for event in reversed(data["events"]):
        saved = finalize_event(store, root, prototype, event, people, vectors, aliases)
        if saved:
            events[event["id"]] = saved
    for index, link in enumerate(data["manual"]):
        if link["a"] in people and link["b"] in people:
            store.create_manual_association(people[link["a"]].person_id, people[link["b"]].person_id,
                                            f"m8-fixture-association-{index}", source=link.get("why"))
    for source in data["people"]:
        if source["state"] == "archived" and source["id"] in people:
            store.archive_person(people[source["id"]].person_id, f"m8-fixture-archive-{source['id']}")
    return people, events
