import { useEffect, useState } from 'react';

/** Returns `value` after it has stopped changing for `delayMs` (used for search-as-you-type). */
export function useDebouncedValue(value, delayMs = 400) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}
