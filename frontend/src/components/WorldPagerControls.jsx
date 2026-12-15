import { useLayoutEffect, useRef } from "react";
import { Button, Group } from "@mantine/core";

export function WorldPagerControls({ name = null, size = "compact-xs", justify = null, hideWhenEmpty = false, hasPrevious, hasNext, loading, onPage, previousLabel, nextLabel }) {
  const backwardsLabel = previousLabel || (name ? `Previous ${name} page` : "Previous");
  const forwardsLabel = nextLabel || (name ? `Next ${name} page` : "Next");
  const previous = useRef(null);
  const next = useRef(null);
  const activation = useRef(null);
  useLayoutEffect(() => {
    if (loading) return;
    const active = activation.current;
    if (!active) return;
    activation.current = null;
    const sameDirectionAvailable = active.backwards ? hasPrevious : hasNext;
    const otherDirectionAvailable = active.backwards ? hasNext : hasPrevious;
    const target = sameDirectionAvailable
      ? (active.backwards ? previous.current : next.current)
      : otherDirectionAvailable
        ? (active.backwards ? next.current : previous.current)
        : null;
    if (!target) return;
    if (active.element.isConnected && document.activeElement !== active.element) return;
    if (!active.element.isConnected && document.activeElement !== document.body) return;
    target.focus();
  }, [hasPrevious, hasNext, loading]);

  if (hideWhenEmpty && !hasPrevious && !hasNext) return null;
  const button = (ref, label, available, backwards) => (
    <Button ref={ref} size={size} variant="default" tabIndex={available ? 0 : -1}
      aria-disabled={loading || !available} data-disabled={loading || !available || undefined}
      onClick={() => {
        if (loading || !available) return;
        activation.current = { backwards, element: ref.current };
        ref.current?.focus();
        onPage(backwards);
      }}>
      {label}
    </Button>
  );
  return <Group gap={4} justify={justify}>
    {button(previous, backwardsLabel, hasPrevious, true)}
    {button(next, forwardsLabel, hasNext, false)}
  </Group>;
}
