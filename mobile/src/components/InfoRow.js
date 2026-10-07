import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import AppText from './AppText';

/** Label on the left, value on the right (stacks nicely on narrow screens). `children` replaces `value`. */
export default function InfoRow({ label, value, children, last = false }) {
  return (
    <View style={[styles.row, !last && styles.divider]}>
      <AppText variant="body" color={colors.textSecondary} style={styles.label}>
        {label}
      </AppText>
      <View style={styles.value}>
        {children ?? (
          <AppText variant="bodyStrong" style={styles.valueText}>
            {value || '—'}
          </AppText>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    paddingVertical: spacing.md,
    gap: spacing.md,
  },
  divider: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  label: { flexShrink: 0, maxWidth: '40%' },
  value: { flex: 1, alignItems: 'flex-end' },
  valueText: { textAlign: 'right' },
});
