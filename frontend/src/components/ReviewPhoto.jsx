import { Fragment, useState } from "react";
import { IconCheck, IconClock, IconPlus, IconX } from "@tabler/icons-react";
import { mediaUrl } from "../utils.js";
import { Portrait, faceLabel } from "./ReviewFaces.jsx";
import { photoBoxStyle } from "./PhotoGeometry.jsx";

export function facesInPhoto(review, path) {
  return review.faces.filter(face => face.source_image === path)
    .sort((left, right) => (left.box?.x ?? Infinity) - (right.box?.x ?? Infinity));
}

export function reviewPhotoPath(review, selectedId) {
  const selected = review.faces.find(face => face.face_id === selectedId);
  if (selected) return selected.source_image;
  const detected = new Set(review.faces.map(face => face.source_image));
  return review.media?.find(item => detected.has(item.media_path))?.media_path
    ?? review.faces[0]?.source_image ?? review.media?.[0]?.media_path;
}

export function ReviewPhoto({ review, people, annotations, selectedId, disabled, onFace }) {
  const [loaded, setLoaded] = useState(null);
  const [failed, setFailed] = useState(null);
  const paths = [...new Set([...(review.media || []).map(item => item.media_path), ...review.faces.map(face => face.source_image)])];
  const groups = paths.map((path, index) => ({ path, number: index + 1, faces: facesInPhoto(review, path) }));
  const path = reviewPhotoPath(review, selectedId);
  const photo = groups.find(group => group.path === path);
  const ready = loaded?.path === path && loaded?.width > 0;
  return <section className="review-evidence" aria-label="Photographs and faces">
    <div className="review-lightbox">
      {path && failed !== path ? <div className="review-image-frame">
        <img src={mediaUrl(path)} alt="Photograph being reviewed" onError={() => setFailed(path)}
          onLoad={event => setLoaded({ path, width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight })} />
        {ready && annotations && photo?.faces.map((face, index) => face.box &&
          <button type="button" key={face.face_id} disabled={disabled} data-selected={selectedId === face.face_id} className="review-box" aria-label={`Inspect face ${index + 1}`}
            style={photoBoxStyle(face.box, loaded)}
            onClick={() => onFace(face)}><span>{index + 1}</span></button>)}
      </div> : <span>Photograph unavailable</span>}
    </div>
    <div className="review-evidence-strip" aria-label="Faces in this Event">
      {groups.filter(group => group.faces.length).map((group, groupIndex) => <Fragment key={group.path ?? "missing"}>
        {groupIndex > 0 && <span aria-hidden="true" className="review-strip-divider" />}
        {group.faces.map((face, index) => {
          const Mark = face.decision === "EXCLUDE" ? IconX : face.decision === "ACCEPT_NEW_PERSON" ? IconPlus : face.skipped || face.decision === "SKIP" ? IconClock : IconCheck;
          const label = `Photo ${group.number}, face ${index + 1} · ${faceLabel(face, people)}`;
          return <button type="button" key={face.face_id} data-review-face aria-pressed={selectedId ? selectedId === face.face_id : undefined}
            disabled={disabled} title={label} aria-label={label} onClick={() => onFace(face)}>
            <Portrait path={face.crop_path} /><small>{index + 1}</small>
            {(face.decision || face.skipped) && <i data-decision={face.decision || "SKIP"}><Mark size={11} stroke={3} /></i>}
          </button>;
        })}
      </Fragment>)}
      <span className="review-strip-count">{review.identity_resolved} of {review.identity_total} decided</span>
    </div>
  </section>;
}
