import { useLayoutEffect, useRef } from "react";
import { Button, Group } from "@mantine/core";

export function WorldPagerControls({ name = null, size = "compact-xs", justify = null, hideWhenEmpty = false, hasPrevious, hasNext, loading, onPage, previousLabel, nextLabel }) {
  const backwardsLabel = previousLabel || (name ? `Previous ${name} page` : "Previous");
  const forwardsLabel = nextLabel || (name ? `Next ${name} page` : "Next");
  const previous = useRef(null);
  const next = useRef(null);
  useLayoutEffect(() => {
    if (loading) return;
    if (!hasPrevious && hasNext && document.activeElement === previous.current) next.current?.focus();
    if (!hasNext && hasPrevious && document.activeElement === next.current) previous.current?.focus();
  }, [hasPrevious, hasNext, loading]);

  if (hideWhenEmpty && !hasPrevious && !hasNext) return null;
  const button = (ref, label, available, backwards) => (
    <Button ref={ref} size={size} variant="default" tabIndex={available ? 0 : -1}
      aria-disabled={loading || !available} data-disabled={loading || !available || undefined}
      onClick={() => { if (!loading && available) onPage(backwards); }}>
      {label}
    </Button>
  );
  return <Group gap={4} justify={justify}>
    {button(previous, backwardsLabel, hasPrevious, true)}
    {button(next, forwardsLabel, hasNext, false)}
  </Group>;
}
