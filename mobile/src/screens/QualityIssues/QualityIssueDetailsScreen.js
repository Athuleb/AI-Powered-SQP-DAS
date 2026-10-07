import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useState } from 'react';
import { Alert, Pressable, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import DocumentCard from '../../components/DocumentCard';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import IconBadge from '../../components/IconBadge';
import InfoRow from '../../components/InfoRow';
import LoadingView from '../../components/LoadingView';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import SelectField from '../../components/SelectField';
import SectionHeader from '../../components/SectionHeader';
import StatusBadge from '../../components/StatusBadge';
import { colors } from '../../constants/colors';
import { PHASES } from '../../constants/config';
import { spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { ISSUE_STATUS } from '../../constants/status';
import { useAsync } from '../../hooks/useAsync';
import { useReloadOnFocus } from '../../hooks/useReloadOnFocus';
import {
  assignQualityIssue,
  changeQualityIssueStatus,
  getAssignees,
  getDocuments,
  getQualityIssue,
} from '../../services/dataService';
import { showComingSoon } from '../../utils/comingSoon';
import { formatDate, formatDateTime, formatQuantity } from '../../utils/formatters';

const REPORTS = [
  {
    route: ROUTES.SCAR,
    label: 'SCAR',
    description: 'Supplier Corrective Action Request',
    icon: 'file-document-edit-outline',
  },
  {
    route: ROUTES.EIGHT_D,
    label: '8D Report',
    description: 'Eight-discipline problem solving',
    icon: 'format-list-numbered',
  },
  {
    route: ROUTES.FAIR,
    label: 'FAIR',
    description: 'First Article Inspection Report',
    icon: 'ruler-square',
  },
  {
    route: ROUTES.CORRECTIVE_ACTION,
    label: 'Corrective Action',
    description: 'Action tracking and effectiveness',
    icon: 'wrench-outline',
  },
];

function ReportRow({ report, last, onPress }) {
  return (
    <Pressable
      onPress={onPress}
      android_ripple={{ color: colors.primaryLight }}
      accessibilityRole="button"
      accessibilityLabel={`Open ${report.label}`}
      style={[styles.reportRow, !last && styles.reportDivider]}
    >
      <IconBadge icon={report.icon} size={38} />
      <View style={styles.reportText}>
        <AppText variant="bodyStrong">{report.label}</AppText>
        <AppText variant="caption" color={colors.textSecondary} numberOfLines={2}>
          {report.description}
        </AppText>
        <AppText variant="caption" color={colors.textMuted}>
          Not generated
        </AppText>
      </View>
      <MaterialCommunityIcons name="chevron-right" size={22} color={colors.textMuted} />
    </Pressable>
  );
}

export default function QualityIssueDetailsScreen({ navigation, route }) {
  const { issueId } = route.params;
  const issue = useAsync(() => getQualityIssue(issueId), issueId);
  const documents = useAsync(() => getDocuments({ issueId }), issueId);
  const [busy, setBusy] = useState(false);
  useReloadOnFocus(issue.reload); // reflect edits made in the form

  // The engineer list is only needed (and only allowed) for users who can assign.
  const canAssign = Boolean(issue.data?.permissions?.canAssign);
  const assignees = useAsync(
    () => (canAssign ? getAssignees() : Promise.resolve([])),
    canAssign ? 'assign' : 'none',
  );

  if (issue.loading && !issue.data) return <LoadingView message="Loading issue…" />;
  if (issue.error && !issue.data) return <ErrorView error={issue.error} onRetry={issue.reload} />;

  const data = issue.data;
  const issueDocs = documents.data ?? [];
  const defectRate = data.quantityInspected
    ? `${((data.quantityAffected / data.quantityInspected) * 100).toFixed(1)}%`
    : '—';
  const openReport = (reportRoute) => navigation.navigate(reportRoute, { issueId: data.id });
  const permissions = data.permissions ?? {};
  const allowedStatuses = data.allowedStatuses ?? [];

  // Runs a mutation, then re-reads the issue so the screen shows what the server stored.
  const mutate = async (action, failureTitle) => {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      Alert.alert(failureTitle, error.message);
    } finally {
      await issue.reload({ silent: true });
      setBusy(false);
    }
  };

  const confirmStatusChange = (status) => {
    const label = ISSUE_STATUS[status]?.label ?? status;
    Alert.alert('Change status', `Move ${data.issueNumber} to "${label}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Confirm',
        onPress: () =>
          mutate(() => changeQualityIssueStatus(data.id, status), 'Could not change status'),
      },
    ]);
  };

  const assignOptions = [
    { value: 'NONE', label: 'Unassigned' },
    ...(assignees.data ?? []).map((person) => ({ value: person.id, label: person.fullName })),
  ];
  const handleAssign = (value) => {
    const engineerId = value === 'NONE' ? null : value;
    if (engineerId === data.assignedEngineerId) return;
    mutate(() => assignQualityIssue(data.id, engineerId), 'Could not assign issue');
  };

  return (
    <ScreenContainer onRefresh={issue.refresh} refreshing={issue.refreshing}>
      <AppCard>
        <AppText variant="h2" color={colors.primary}>
          {data.issueNumber}
        </AppText>
        <AppText variant="h3" style={styles.defectTitle}>
          {data.title}
        </AppText>
        <AppText variant="body" color={colors.textSecondary}>
          {data.defectType}
        </AppText>
        <View style={styles.badges}>
          <StatusBadge type="severity" value={data.severity} />
          <StatusBadge type="issue" value={data.status} />
        </View>
      </AppCard>

      {permissions.canEdit ? (
        <AppButton
          title="Edit Issue"
          icon="pencil-outline"
          variant="outline"
          style={styles.actionButton}
          onPress={() => navigation.navigate(ROUTES.ISSUE_FORM, { issueId: data.id })}
        />
      ) : null}

      {permissions.canChangeStatus || permissions.canAssign ? (
        <>
          <SectionHeader title="Workflow" />
          <AppCard>
            {permissions.canChangeStatus ? (
              <>
                <AppText variant="label" color={colors.textMuted} style={styles.workflowLabel}>
                  CHANGE STATUS
                </AppText>
                {allowedStatuses.length === 0 ? (
                  <AppText variant="body" color={colors.textSecondary}>
                    No further status changes are available.
                  </AppText>
                ) : (
                  <View style={styles.statusButtons}>
                    {allowedStatuses.map((status) => (
                      <AppButton
                        key={status}
                        title={ISSUE_STATUS[status]?.label ?? status}
                        variant={status === 'REJECTED' ? 'dangerOutline' : 'secondary'}
                        compact
                        loading={busy}
                        onPress={() => confirmStatusChange(status)}
                      />
                    ))}
                  </View>
                )}
              </>
            ) : null}
            {permissions.canAssign ? (
              <SelectField
                label="Assigned Engineer"
                icon="account-outline"
                value={data.assignedEngineerId ?? 'NONE'}
                options={assignOptions}
                onChange={handleAssign}
                disabled={busy || assignees.loading}
                error={assignees.error?.message}
                style={permissions.canChangeStatus ? styles.assignField : styles.assignFieldFirst}
              />
            ) : null}
          </AppCard>
        </>
      ) : null}

      <SectionHeader title="Issue Information" />
      <AppCard>
        <InfoRow label="Issue Number" value={data.issueNumber} />
        <InfoRow label="Severity">
          <StatusBadge type="severity" value={data.severity} />
        </InfoRow>
        <InfoRow label="Status">
          <StatusBadge type="issue" value={data.status} />
        </InfoRow>
        <InfoRow label="Assigned Engineer" value={data.assignedEngineerName ?? 'Unassigned'} />
        <InfoRow label="Reported" value={formatDate(data.reportedDate)} />
        <InfoRow label="Due Date" value={formatDate(data.dueDate)} />
        <InfoRow label="Created By" value={data.createdByName} />
        <InfoRow label="Created" value={formatDateTime(data.createdAt)} />
        <InfoRow
          label="Last Updated"
          value={`${formatDateTime(data.updatedAt)}${data.updatedByName ? ` by ${data.updatedByName}` : ''}`}
          last
        />
      </AppCard>

      <SectionHeader title="Supplier Information" />
      <AppCard
        onPress={() =>
          navigation.navigate(ROUTES.SUPPLIER_DETAILS, { supplierId: data.supplierId })
        }
        accessibilityLabel={`Open supplier ${data.supplierName}`}
      >
        <View style={styles.supplierRow}>
          <IconBadge icon="factory" size={40} />
          <AppText variant="bodyStrong" style={styles.supplierName} numberOfLines={2}>
            {data.supplierName}
          </AppText>
          <MaterialCommunityIcons name="chevron-right" size={22} color={colors.textMuted} />
        </View>
      </AppCard>

      <SectionHeader title="Part Information" />
      <AppCard>
        <InfoRow label="Part Number" value={data.partNumber} />
        <InfoRow label="Part Name" value={data.partName} />
        <InfoRow label="Drawing" value={data.drawingNumber} />
        <InfoRow label="Material" value={data.material} last />
      </AppCard>

      <SectionHeader title="Defect Information" />
      <AppCard>
        <InfoRow label="Defect Type" value={data.defectType} />
        <InfoRow
          label="Units Affected"
          value={
            data.quantityAffected === null || data.quantityInspected === null
              ? '—'
              : formatQuantity(data.quantityAffected, data.quantityInspected)
          }
        />
        <InfoRow label="Defect Rate" value={defectRate} last />
        <AppText variant="label" color={colors.textMuted} style={styles.descriptionLabel}>
          DESCRIPTION
        </AppText>
        <AppText variant="body">{data.description}</AppText>
      </AppCard>

      <SectionHeader title="Documents" />
      {issueDocs.length === 0 ? (
        <AppCard>
          <EmptyState
            icon="file-document-outline"
            title="No documents attached"
            message="Upload inspection reports, drawings or photos for this issue."
          />
        </AppCard>
      ) : (
        <View style={styles.list}>
          {issueDocs.map((doc) => (
            <DocumentCard key={doc.id} document={doc} />
          ))}
        </View>
      )}
      <AppButton
        title="Upload Document"
        icon="cloud-upload-outline"
        variant="outline"
        style={styles.actionButton}
        onPress={() =>
          showComingSoon(
            'Document upload',
            PHASES.DOCUMENTS,
            'Document upload will be enabled in Phase 3.',
          )
        }
      />

      <SectionHeader title="AI Analysis" />
      <AppCard>
        <View style={styles.analysisHeader}>
          <MaterialCommunityIcons name="robot-outline" size={22} color={colors.primary} />
          <AppText variant="bodyStrong" style={styles.flex}>
            No analysis available yet
          </AppText>
          <StatusBadge label="Not started" tone="neutral" />
        </View>
        <NoticeBanner
          message={`AI analysis will be available in Phase ${PHASES.AI_ANALYSIS}.`}
          style={styles.notice}
        />
        <AppButton
          title="Run AI Analysis"
          icon="robot-outline"
          style={styles.actionButton}
          onPress={() => showComingSoon('AI analysis', PHASES.AI_ANALYSIS)}
        />
        <AppButton
          title="Open AI Analysis Workspace"
          variant="ghost"
          onPress={() => openReport(ROUTES.AI_ANALYSIS)}
        />
      </AppCard>

      <SectionHeader title="Reports" subtitle="Open a report workspace or generate a draft." />
      <AppCard padded={false}>
        {REPORTS.map((report, index) => (
          <ReportRow
            key={report.route}
            report={report}
            last={index === REPORTS.length - 1}
            onPress={() => openReport(report.route)}
          />
        ))}
      </AppCard>
      <View style={styles.generateRow}>
        <AppButton
          title="Generate SCAR"
          variant="secondary"
          onPress={() => showComingSoon('SCAR generation', PHASES.REPORT_GENERATION)}
        />
        <AppButton
          title="Generate 8D"
          variant="secondary"
          onPress={() => showComingSoon('8D generation', PHASES.REPORT_GENERATION)}
        />
        <AppButton
          title="Generate FAIR"
          variant="secondary"
          onPress={() => showComingSoon('FAIR generation', PHASES.REPORT_GENERATION)}
        />
      </View>
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  defectTitle: { marginTop: spacing.xs },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginTop: spacing.md },
  workflowLabel: { marginBottom: spacing.sm },
  statusButtons: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  assignField: { marginTop: spacing.lg, marginBottom: 0 },
  assignFieldFirst: { marginBottom: 0 },
  supplierRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  supplierName: { flex: 1 },
  descriptionLabel: { marginTop: spacing.md, marginBottom: spacing.xs },
  list: { gap: spacing.md },
  actionButton: { marginTop: spacing.md },
  analysisHeader: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  notice: { marginTop: spacing.md },
  reportRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.md },
  reportDivider: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  reportText: { flex: 1 },
  generateRow: { gap: spacing.sm, marginTop: spacing.md },
});
