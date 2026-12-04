# Observations about the current application

Seen while recording at baseline `868f8046` on the synthetic database. Kept here for later engineering investigation. Not investigated further and not fixed; none is a design decision.

| # | Observation | Where seen | What is known |
|---|---|---|---|
| 1 | Moving a photo that belongs to a multi-face Event to another person failed with "Event Relation no longer matches its participants". | While recording r2 `d1-profile` (move a face to another person) | The recording then used a photo from a single-face Event, which moved. Cause not investigated. |
| 2 | After Attach Media completed, Review photos kept an "Attach Media draft — Retry Attach Media / Cancel Attach Media" panel. The Event had gained the photo. | r2 `d8-attach`; still present at the start of r3 `e5-attach` | In r3, Retry on that panel answered "No new media to attach. Cancel this draft or select new occurrence media." Cancel → "Cancel attachment" answered "Queue session and its pending photos were discarded" and the panel went away. The Event kept its photo. |
| 3 | A fresh instance took about 30 seconds to start listening. | Starting disposable instances in r2 | Consistent with a reverse host-name lookup at start-up on this machine. Not confirmed on another machine. |
| 4 | Connections › scoped relationship evidence shows "Evidence navigation remains reserved for P10-F5." | r3 `e4-world`; `frontend/src/views/WorldPersonDrilldownView.jsx:263` | A known reserved item rather than a defect. Listed because the prototype offers "Open Event record" there (D-R3-4). |
