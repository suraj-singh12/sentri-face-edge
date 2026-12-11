import { useEffect, useRef } from "react";

// Refresh only a copy already being verified. Closing the screen stops requests.
export function useRecoveryVerification(pending, refresh) {
  const callback = useRef(refresh);
  callback.current = refresh;
  useEffect(() => {
    if (!pending) return;
    let active = true;
    let timer;
    const deadline = Date.now() + 15 * 60_000;
    const tick = async () => {
      try {
        await callback.current(() => active);
      } catch {
        // A temporary read failure leaves the confirmed status untouched.
      }
      if (active && Date.now() < deadline) timer = setTimeout(tick, 3000);
    };
    timer = setTimeout(tick, 1000);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [pending]);
}
