import { useState } from "react";
import { Button, SegmentedControl, useMantineColorScheme } from "@mantine/core";
import { IconKey, IconLock, IconShield } from "@tabler/icons-react";
import { SfNote, SfRow, SfRows, SfSection } from "../components/R4Layout.jsx";
import { ROLE_GUIDE, roleSummary } from "../utils/roles.js";

export function PersonalSettingsPanel({ user, onChangePassword, onLock }) {
  const { colorScheme, setColorScheme } = useMantineColorScheme();
  const [locking, setLocking] = useState(false);
  const [lockError, setLockError] = useState("");
  const lock = async () => {
    setLockError("");
    setLocking(true);
    try {
      await onLock();
    } catch {
      setLockError("Could not lock SentriFace. Try again.");
      setLocking(false);
    }
  };
  const name = user?.display_name || user?.username;
  const roles = user?.roles || [];
  const who = [name, roleSummary(roles)].filter(Boolean).join(" · ");
  const signedIn = roles.length === 1 && ROLE_GUIDE[roles[0]] ? `${who}. ${ROLE_GUIDE[roles[0]]}` : who;
  return (
    <div className="personal-settings">
      <SfSection title="Appearance" aria-label="Appearance">
        <SfRows>
          <SfRow title="Theme" description="Light, dark, or follow this computer.">
            <SegmentedControl size="xs" aria-label="Theme" value={colorScheme} onChange={setColorScheme} data={[{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }, { value: "auto", label: "System" }]} />
          </SfRow>
        </SfRows>
      </SfSection>
      <SfSection title="Your session" aria-label="Your session">
        <SfRows>
          <SfRow title="Signed in as" description={signedIn}>
            <Button variant="default" leftSection={<IconKey size={14} />} onClick={onChangePassword}>Change password…</Button>
          </SfRow>
          <SfRow title="Lock now" description="Your place is kept. Sign in again to open your library.">
            <Button variant="default" leftSection={<IconLock size={14} />} onClick={lock} loading={locking}>Lock SentriFace</Button>
          </SfRow>
        </SfRows>
        {lockError && <SfNote tone="crit" role="alert" className="sf-section-foot">{lockError}</SfNote>}
      </SfSection>
      <SfSection title="Privacy" aria-label="Privacy">
        <div className="sf-card pad">
          <SfNote tone="pos" icon={IconShield}>SentriFace works entirely on this computer. Photos, faces and records stay here, and the app does not use the internet.</SfNote>
        </div>
      </SfSection>
    </div>
  );
}
