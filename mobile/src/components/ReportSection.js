import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import AppCard from './AppCard';
import AppText from './AppText';

export const PENDING_AI_TEXT = 'Pending — will be drafted by AI in a later phase.';

/**
 * Card used by the SCAR / 8D / FAIR screens. `content` is real data when it
 * exists (e.g. the issue description); otherwise a clear "pending" state is shown.
 */
export default function ReportSection({
  code,
  title,
  content,
  pendingText = PENDING_AI_TEXT,
  style,
}) {
  return (
    <AppCard style={[styles.card, style]}>
      <View style={styles.header}>
        {code ? (
          <View style={styles.code}>
            <AppText variant="badge" color={colors.textOnPrimary}>
              {code}
            </AppText>
          </View>
        ) : null}
        <AppText variant="h3" style={styles.title}>
          {title}
        </AppText>
      </View>
      {content ? (
        <AppText variant="body" color={colors.textPrimary}>
          {content}
        </AppText>
      ) : (
        <View style={styles.pending}>
          <AppText variant="body" color={colors.textMuted}>
            {pendingText}
          </AppText>
        </View>
      )}
    </AppCard>
  );
}

const styles = StyleSheet.create({
  card: { marginBottom: spacing.md },
  header: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, marginBottom: spacing.sm },
  code: {
    backgroundColor: colors.primary,
    borderRadius: radius.sm,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  title: { flex: 1 },
  pending: {
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: spacing.md,
    backgroundColor: colors.surfaceMuted,
  },
});
