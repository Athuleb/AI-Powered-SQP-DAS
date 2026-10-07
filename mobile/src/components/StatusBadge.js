import { StyleSheet, View } from 'react-native';

import { tones } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import {
  DOCUMENT_STATUS,
  ISSUE_STATUS,
  ROLES,
  SEVERITY,
  SUPPLIER_STATUS,
  USER_ACTIVE_STATUS,
} from '../constants/status';
import AppText from './AppText';

const REGISTRIES = {
  severity: SEVERITY,
  issue: ISSUE_STATUS,
  supplier: SUPPLIER_STATUS,
  document: DOCUMENT_STATUS,
  role: ROLES,
  userActive: USER_ACTIVE_STATUS,
};

/**
 * Pill badge. Either pass `type` + `value` (looked up in constants/status.js)
 * or an explicit `label` + `tone`.
 */
export default function StatusBadge({ type, value, label, tone = 'neutral', style }) {
  const entry = type ? REGISTRIES[type]?.[value] : undefined;
  const text = entry?.label ?? label ?? String(value ?? '');
  const palette = tones[entry?.tone ?? tone] ?? tones.neutral;

  return (
    <View style={[styles.badge, { backgroundColor: palette.bg }, style]}>
      <AppText variant="badge" color={palette.fg} numberOfLines={1}>
        {text.toUpperCase()}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
    borderRadius: radius.pill,
  },
});
