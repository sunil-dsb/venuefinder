import { useEffect, useRef } from "react";

export function usePolling(callback, interval, active) {
  const savedCallback = useRef(callback);

  useEffect(() => {
    savedCallback.current = callback;
  }, [callback]);

  useEffect(() => {
    if (!active) return;
    const tick = () => savedCallback.current();
    tick();
    const id = setInterval(tick, interval);
    return () => clearInterval(id);
  }, [interval, active]);
}
