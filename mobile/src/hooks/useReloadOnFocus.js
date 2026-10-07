import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef } from 'react';

/**
 * Silently reloads data when a screen regains focus (e.g. after returning from
 * a create / edit form), skipping the initial focus because the screen has
 * just loaded its data on mount.
 */
export function useReloadOnFocus(reload) {
  const skipNext = useRef(true);
  useFocusEffect(
    useCallback(() => {
      if (skipNext.current) {
        skipNext.current = false;
        return;
      }
      reload({ silent: true });
    }, [reload]),
  );
}
