import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import { formatDate } from '../utils/formatters';
import AppCard from './AppCard';
import AppText from './AppText';
import StatusBadge from './StatusBadge';

function Field({ label, value }) {
  return (
    <View style={styles.field}>
      <AppText variant="caption" color={colors.textMuted}>
        {label}
      </AppText>
      <AppText variant="bodyStrong" numberOfLines={2}>
        {value}
      </AppText>
    </View>
  );
}

export default function IssueCard({ issue, onPress, style }) {
  return (
    <AppCard
      onPress={onPress}
      style={style}
      accessibilityLabel={`${issue.issueNumber}, ${issue.defectType}`}
    >
      <View style={styles.top}>
        <AppText variant="h3" color={colors.primary}>
          {issue.issueNumber}
        </AppText>
        <View style={styles.date}>
          <MaterialCommunityIcons
            name="calendar-blank-outline"
            size={14}
            color={colors.textMuted}
          />
          <AppText variant="caption" color={colors.textMuted}>
            {formatDate(issue.reportedDate)}
          </AppText>
        </View>
      </View>

      <AppText variant="bodyStrong" style={styles.defect}>
        {issue.defectType}
      </AppText>

      <View style={styles.fields}>
        <Field label="Supplier" value={issue.supplierName} />
        <Field label="Part" value={issue.partNumber} />
      </View>
      <View style={styles.fields}>
        <Field label="Assigned to" value={issue.assignedEngineerName ?? 'Unassigned'} />
        <Field label="Due" value={issue.dueDate ? formatDate(issue.dueDate) : '—'} />
      </View>

      <View style={styles.badges}>
        <StatusBadge type="severity" value={issue.severity} />
        <StatusBadge type="issue" value={issue.status} />
      </View>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  date: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  defect: { marginTop: spacing.xs },
  fields: { flexDirection: 'row', gap: spacing.lg, marginTop: spacing.md },
  field: { flex: 1, gap: 2 },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginTop: spacing.md },
});
