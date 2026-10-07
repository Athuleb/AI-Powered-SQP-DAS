import { useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppInput from '../../components/AppInput';
import AppText from '../../components/AppText';
import FilterChips from '../../components/FilterChips';
import LinkedIssueCard from '../../components/LinkedIssueCard';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import { colors } from '../../constants/colors';
import { PHASES } from '../../constants/config';
import { spacing } from '../../constants/layout';
import { CORRECTIVE_ACTION_STATUS } from '../../constants/status';
import { useLinkedIssue } from '../../hooks/useLinkedIssue';
import { showComingSoon } from '../../utils/comingSoon';
import { formatDate } from '../../utils/formatters';

const STATUS_OPTIONS = CORRECTIVE_ACTION_STATUS.map((value) => ({ value, label: value }));

const EMPTY_FORM = {
  problem: '',
  rootCause: '',
  action: '',
  responsiblePerson: '',
  dueDate: '',
  verification: '',
  effectiveness: '',
  status: 'Open',
};

export default function CorrectiveActionScreen({ route }) {
  const linked = useLinkedIssue(route.params?.issueId);
  const issue = linked.issue;

  // Fields that already exist on the quality issue are used as defaults; anything
  // the user types is kept separately and wins over the default.
  const defaults = useMemo(
    () =>
      issue
        ? {
            problem: issue.description,
            responsiblePerson: issue.assignedEngineerName ?? '',
            dueDate: formatDate(issue.dueDate),
          }
        : {},
    [issue],
  );
  const [edits, setEdits] = useState({});
  const form = { ...EMPTY_FORM, ...defaults, ...edits };

  const update = (field) => (value) => setEdits((current) => ({ ...current, [field]: value }));

  return (
    <ScreenContainer keyboardAware>
      <LinkedIssueCard linked={linked} />

      <AppCard>
        <AppText variant="h3" style={styles.heading}>
          Corrective Action
        </AppText>

        <AppInput
          label="Problem"
          value={form.problem}
          onChangeText={update('problem')}
          placeholder="Describe the problem"
          multiline
        />
        <AppInput
          label="Root Cause"
          value={form.rootCause}
          onChangeText={update('rootCause')}
          placeholder="Identified root cause"
          multiline
        />
        <AppInput
          label="Action"
          value={form.action}
          onChangeText={update('action')}
          placeholder="Corrective action to be taken"
          multiline
        />
        <AppInput
          label="Responsible Person"
          icon="account-outline"
          value={form.responsiblePerson}
          onChangeText={update('responsiblePerson')}
          placeholder="Name"
        />
        <AppInput
          label="Due Date"
          icon="calendar-blank-outline"
          value={form.dueDate}
          onChangeText={update('dueDate')}
          placeholder="DD Mon YYYY"
        />
        <AppInput
          label="Verification"
          value={form.verification}
          onChangeText={update('verification')}
          placeholder="How the action will be verified"
          multiline
        />
        <AppInput
          label="Effectiveness"
          value={form.effectiveness}
          onChangeText={update('effectiveness')}
          placeholder="Effectiveness review"
          multiline
        />

        <AppText variant="label" color={colors.textSecondary} style={styles.statusLabel}>
          Status
        </AppText>
        <View style={styles.chips}>
          <FilterChips
            options={STATUS_OPTIONS}
            selected={form.status}
            onSelect={update('status')}
          />
        </View>
      </AppCard>

      <NoticeBanner
        message={`Saving corrective actions arrives in Phase ${PHASES.CORE_MANAGEMENT}. AI-suggested actions arrive in Phase ${PHASES.REPORT_GENERATION}.`}
        style={styles.notice}
      />
      <AppButton
        title="Save Corrective Action"
        icon="content-save-outline"
        onPress={() => showComingSoon('Saving corrective actions', PHASES.CORE_MANAGEMENT)}
      />
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  heading: { marginBottom: spacing.lg },
  statusLabel: { marginBottom: spacing.xs },
  // FilterChips pads itself horizontally for full-width lists; undo that inside the card.
  chips: { marginHorizontal: -spacing.lg, marginTop: -spacing.sm },
  notice: { marginVertical: spacing.lg },
});
