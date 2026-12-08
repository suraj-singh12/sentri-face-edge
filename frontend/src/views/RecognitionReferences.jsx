import { useEffect, useState } from "react";
import { Alert, Badge, Button, Checkbox, Card, Group, Image, Modal, Select, SimpleGrid, Stack, Text, Title } from "@mantine/core";
import { IconInfoCircle } from "@tabler/icons-react";
import { mediaUrl } from "../utils.js";
import { usePersistentState } from "../hooks/usePersistentState.js";

export function RecognitionReferences({ opened, onClose, person, data = {}, actions, canMutate, startAdding = false }) {
  const [adding, setAdding] = useState(startAdding);
  const [acknowledged, setAcknowledged] = useState(false);
  const [draft, setDraft] = useState(null);
  const [quality, setQuality] = useState("PROOF_ONLY");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [commands, setCommands] = usePersistentState("sentriface.reference.commands", {});
  useEffect(() => {
    if (opened) {
      setAdding(startAdding || Boolean(data.drafts?.length));
      setDraft(data.drafts?.[0] || null);
      setQuality("PROOF_ONLY");
      setAcknowledged(false);
      setError("");
    }
  }, [opened, person.person_id]);
  const run = async (action) => {
    setBusy(true); setError("");
    try { await action(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  const references = data.references || [];
  return <Modal opened={opened} onClose={() => { if (!busy) onClose(); }} title="Reference Photos" centered size={860} closeButtonProps={{"aria-label":"Close Reference Photos"}}>
    <Stack>
      <Alert color="blue" icon={<IconInfoCircle size={17} />}>Reference photos help recognize {person.name} when there is no known Event. They do not create sightings, Events, or connections.</Alert>
      <Group justify="space-between">
        <Text size="sm" c="dimmed">{data.active_count || 0} of 4 active sources</Text>
        {!adding && <Button variant="default" size="sm" disabled={!canMutate || busy || data.active_count >= 4} onClick={() => { setAdding(true); setAcknowledged(false); }}>Add reference photo…</Button>}
      </Group>
      {data.has_encounter_coverage && <Text size="sm" c="dimmed">Event photos already help recognize this person. Add a reference only if it contributes a useful face image and has no known Event.</Text>}
      {error && <Alert color="red">{error}</Alert>}
      {references.filter(r => r.active).length > data.active_count && <Text size="sm" c="dimmed">Legacy history contains multiple assignments for an exact image. It counts as one active source; retire each active historical assignment to free that source's slot.</Text>}
      {adding && <Stack>
        <Text>Upload a cropped image containing only this person's face. Do not upload group or scene photographs. If this photograph represents a known occurrence, use an Event instead.</Text>
        <Checkbox label="No reliable Event context is available" checked={acknowledged} onChange={e => setAcknowledged(e.currentTarget.checked)} disabled={busy} />
        {!draft && <Button component="label" disabled={!canMutate || !acknowledged || busy || data.active_count >= 4}>
          Select cropped Reference image
          <input type="file" accept="image/*" hidden disabled={!acknowledged || busy || data.active_count >= 4}
            onChange={e => { const file=e.target.files?.[0]; e.target.value=""; if (file) run(async () => {
              const result=await actions.prepare(person.person_id,file); setDraft(result); setQuality("PROOF_ONLY");
              setCommands(c => ({...c, [result.review_id]: crypto.randomUUID()}));
            }); }} />
        </Button>}
        {draft && <>
          <Image src={mediaUrl(draft.image_path)} h={160} fit="contain" alt="Staged Reference Only image" />
          <Text size="sm">{String(draft.quality).toLowerCase() === "bad" ? "One face detected · low quality" : "One face detected"}</Text>
          {String(draft.quality).toLowerCase()==="bad" && <Select allowDeselect={false} label="Poor-quality Reference decision" value={quality} onChange={setQuality}
            data={[{value:"POOR_ACCEPTED",label:"Accept poor quality for recognition"},{value:"PROOF_ONLY",label:"Proof Only — excluded from recognition"}]} />}
          <Group><Button disabled={!canMutate || !acknowledged || busy || (String(draft.quality).toLowerCase() === "bad" && !quality)} onClick={() => run(async () => {
            const id=commands[draft.review_id] || crypto.randomUUID();
            setCommands(c => ({...c, [draft.review_id]: id}));
            let result;
            try {
              result=await actions.confirm(person.person_id,draft,String(draft.quality).toLowerCase()==="bad" ? quality : "GOOD",acknowledged,id);
            } catch (e) {
              // A definitive rejected command needs a new ID after correction.
              // Keep the ID for a lost/network response so retry is exact.
              if (e.status >= 400 && e.status < 500) setCommands(c => ({...c, [draft.review_id]: crypto.randomUUID()}));
              throw e;
            }
            setDraft(null); setAdding(false);
            if (!result.created_reference_ids?.length) setError("Already present, or no new biometric value. No additional Reference slot was used.");
          })}>Confirm Reference Only</Button>
          <Button variant="default" disabled={busy} onClick={() => run(async () => {await actions.cancel(person.person_id,draft.review_id);setDraft(null);setAdding(false);})}>Cancel Reference upload</Button></Group>
        </>}
        {!draft && <Button variant="subtle" disabled={busy} onClick={() => setAdding(false)}>Back to References</Button>}
      </Stack>}
      {data.active_count >= 4 && <Alert color="yellow">Retire an existing Reference before activating another. Four active sources keep Reference Only an exceptional biometric aid, rather than a contextless photo library.</Alert>}
      {[true, false].map(active => {
        const items = references.filter(reference => reference.active === active);
        return <Stack key={String(active)} gap="xs">
          <Title order={3} size="h5">{active ? "Active references" : "Retired references"}</Title>
          {items.length ? <SimpleGrid cols={{ base: 1, xs: 2, sm: 4 }}>
            {items.map(reference => <Card key={reference.reference_id} withBorder padding="sm" className="reference-photo-card">
              <Image src={mediaUrl(reference.crop_path || reference.source_image)} fit="cover" alt="Reference Only photograph" />
              <Group justify="space-between" gap={6} mt="xs">
                <Badge variant="light" color="gray" size="xs">Reference Only</Badge>
                <Text size="xs">{{ GOOD: "Good quality", POOR_ACCEPTED: "Low quality · accepted", PROOF_ONLY: "Proof Only" }[reference.recognition_state] || "Quality unavailable"}</Text>
              </Group>
              {reference.recognition_conflict && <Alert color="yellow" mt="xs">Another person shares this face sample. It stays assigned here and is excluded from recognition until the conflict is resolved.</Alert>}
              <Group justify="flex-end" mt="xs"><Button size="xs" variant="default" disabled={!canMutate || busy || (!active && data.active_count >= 4)}
                onClick={() => run(() => actions.lifecycle(person.person_id, reference.reference_id, !active, crypto.randomUUID()))}>
                {active ? "Retire" : "Restore reference"}
              </Button></Group>
            </Card>)}
          </SimpleGrid> : <Text c="dimmed" size="sm">{active ? "No active reference photos." : "No retired reference photos."}</Text>}
        </Stack>;
      })}
      <Group justify="flex-end"><Button onClick={onClose} disabled={busy}>Done</Button></Group>
    </Stack>
  </Modal>;
}
