import { useNavigation } from '@react-navigation/native';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import { ROUTES } from '../constants/routes';
import AppCard from './AppCard';
import AppText from './AppText';
import StatusBadge from './StatusBadge';

/**
 * Context card at the top of report screens: which quality issue the report
 * belongs to. `linked` is the result of `useLinkedIssue(issueId)`.
 */
export default function LinkedIssueCard({ linked }) {
  const navigation = useNavigation();
  const { issue, loading, error } = linked;

  if (!issue) {
    return (
      <AppCard style={styles.card}>
        <AppText variant="label" color={colors.textMuted}>
          LINKED QUALITY ISSUE
        </AppText>
        <AppText variant="body" color={colors.textSecondary} style={styles.empty}>
          {loading
            ? 'Loading…'
            : error
              ? 'The linked issue could not be loaded.'
              : 'No issue selected. Open a quality issue and choose a report from its Reports section.'}
        </AppText>
      </AppCard>
    );
  }

  return (
    <AppCard
      style={styles.card}
      onPress={() => navigation.navigate(ROUTES.ISSUE_DETAILS, { issueId: issue.id })}
      accessibilityLabel={`Linked issue ${issue.issueNumber}`}
    >
      <AppText variant="label" color={colors.textMuted}>
        LINKED QUALITY ISSUE
      </AppText>
      <View style={styles.row}>
        <AppText variant="h3" color={colors.primary}>
          {issue.issueNumber}
        </AppText>
        <StatusBadge type="severity" value={issue.severity} />
      </View>
      <AppText variant="bodyStrong">{issue.defectType}</AppText>
      <AppText variant="caption" color={colors.textSecondary}>
        {issue.supplierName} · {issue.partNumber}
      </AppText>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  card: { marginBottom: spacing.lg, gap: 2 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.xs,
  },
  empty: { marginTop: spacing.xs },
});
