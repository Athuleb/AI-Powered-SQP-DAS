import { useState } from 'react';
import { Alert, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import DocumentCard from '../../components/DocumentCard';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import InfoRow from '../../components/InfoRow';
import IssueCard from '../../components/IssueCard';
import LoadingView from '../../components/LoadingView';
import ScreenContainer from '../../components/ScreenContainer';
import SectionHeader from '../../components/SectionHeader';
import StatusBadge from '../../components/StatusBadge';
import { scoreColor } from '../../components/SupplierCard';
import { colors } from '../../constants/colors';
import { radius, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { SUPPLIER_STATUS } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { useAsync } from '../../hooks/useAsync';
import { useReloadOnFocus } from '../../hooks/useReloadOnFocus';
import { getDocuments, getSupplier, setSupplierStatus } from '../../services/dataService';
import { formatPercent } from '../../utils/formatters';
import { canManageSuppliers } from '../../utils/permissions';

// What each status change is called on its button.
const STATUS_ACTIONS = {
  ACTIVE: { title: 'Activate', variant: 'secondary', icon: 'check-circle-outline' },
  INACTIVE: { title: 'Deactivate', variant: 'outline', icon: 'pause-circle-outline' },
  SUSPENDED: { title: 'Suspend', variant: 'dangerOutline', icon: 'cancel' },
};

function Stat({ label, value, color = colors.textPrimary }) {
  return (
    <View style={styles.stat}>
      <AppText variant="h1" color={color}>
        {value}
      </AppText>
      <AppText variant="caption" color={colors.textSecondary}>
        {label}
      </AppText>
    </View>
  );
}

export default function SupplierDetailsScreen({ navigation, route }) {
  const { supplierId } = route.params;
  const { user } = useAuth();
  const supplier = useAsync(() => getSupplier(supplierId), supplierId);
  const documents = useAsync(() => getDocuments({ supplierId }), supplierId);
  const [changingStatus, setChangingStatus] = useState(false);
  useReloadOnFocus(supplier.reload); // reflect edits made in the form

  if (supplier.loading && !supplier.data) return <LoadingView message="Loading supplier…" />;
  if (supplier.error && !supplier.data)
    return <ErrorView error={supplier.error} onRetry={supplier.reload} />;

  const data = supplier.data;
  const supplierDocs = documents.data ?? [];
  const canManage = canManageSuppliers(user);

  const confirmStatusChange = (status) => {
    const action = STATUS_ACTIONS[status];
    Alert.alert(
      `${action.title} supplier`,
      `${action.title} ${data.name}? The supplier record and its issue history are kept.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: action.title,
          style: status === 'SUSPENDED' ? 'destructive' : 'default',
          onPress: async () => {
            setChangingStatus(true);
            try {
              await setSupplierStatus(data.id, status);
              await supplier.reload({ silent: true });
            } catch (error) {
              Alert.alert('Could not update status', error.message);
            } finally {
              setChangingStatus(false);
            }
          },
        },
      ],
    );
  };

  return (
    <ScreenContainer onRefresh={supplier.refresh} refreshing={supplier.refreshing}>
      <AppCard>
        <View style={styles.titleRow}>
          <View style={styles.titles}>
            <AppText variant="h2">{data.name}</AppText>
            <AppText variant="bodyStrong" color={colors.primary}>
              {data.supplierCode}
            </AppText>
          </View>
          <StatusBadge type="supplier" value={data.status} />
        </View>
        <View style={styles.scoreBox}>
          <AppText variant="caption" color={colors.textSecondary}>
            Quality Rating
          </AppText>
          <AppText variant="display" color={scoreColor(data.qualityRating)}>
            {data.qualityRating === null ? 'Not rated' : formatPercent(data.qualityRating)}
          </AppText>
        </View>
      </AppCard>

      {canManage ? (
        <View style={styles.actions}>
          <AppButton
            title="Edit Supplier"
            icon="pencil-outline"
            onPress={() => navigation.navigate(ROUTES.SUPPLIER_FORM, { supplierId: data.id })}
          />
          {Object.keys(STATUS_ACTIONS)
            .filter((status) => status !== data.status)
            .map((status) => (
              <AppButton
                key={status}
                title={STATUS_ACTIONS[status].title}
                icon={STATUS_ACTIONS[status].icon}
                variant={STATUS_ACTIONS[status].variant}
                loading={changingStatus}
                onPress={() => confirmStatusChange(status)}
              />
            ))}
          <AppText variant="caption" color={colors.textMuted}>
            Current status: {SUPPLIER_STATUS[data.status]?.label ?? data.status}. Suppliers are
            deactivated, never deleted.
          </AppText>
        </View>
      ) : null}

      <SectionHeader title="Supplier Information" />
      <AppCard>
        <InfoRow label="Supplier Name" value={data.name} />
        <InfoRow label="Supplier Code" value={data.supplierCode} />
        <InfoRow label="Company" value={data.companyName} />
        <InfoRow label="Contact Person" value={data.contactPerson} />
        <InfoRow label="Email" value={data.email} />
        <InfoRow label="Phone" value={data.phone} />
        <InfoRow label="Address" value={data.address} />
        <InfoRow
          label="Location"
          value={[data.city, data.state, data.country].filter(Boolean).join(', ')}
          last
        />
      </AppCard>

      <View style={styles.stats}>
        <AppCard style={styles.statCard}>
          <Stat label="Total Issues" value={data.totalIssues} />
        </AppCard>
        <AppCard style={styles.statCard}>
          <Stat
            label="Open Issues"
            value={data.openIssues}
            color={data.openIssues > 0 ? colors.warning : colors.textPrimary}
          />
        </AppCard>
        <AppCard style={styles.statCard}>
          <Stat label="Closed Issues" value={data.closedIssues} color={colors.success} />
        </AppCard>
      </View>

      <SectionHeader title="Recent Issues" />
      {data.recentIssues.length === 0 ? (
        <EmptyState
          icon="clipboard-check-outline"
          title="No issues"
          message="This supplier has no quality issues."
        />
      ) : (
        <View style={styles.list}>
          {data.recentIssues.map((issue) => (
            <IssueCard
              key={issue.id}
              issue={issue}
              onPress={() => navigation.navigate(ROUTES.ISSUE_DETAILS, { issueId: issue.id })}
            />
          ))}
        </View>
      )}

      <SectionHeader title="Documents" />
      {supplierDocs.length === 0 ? (
        <EmptyState
          icon="file-document-outline"
          title="No documents"
          message="Documents linked to this supplier will appear here."
        />
      ) : (
        <View style={styles.list}>
          {supplierDocs.map((doc) => (
            <DocumentCard key={doc.id} document={doc} />
          ))}
        </View>
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  titleRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: spacing.md,
  },
  titles: { flex: 1, gap: 2 },
  scoreBox: {
    marginTop: spacing.lg,
    padding: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceMuted,
  },
  actions: { gap: spacing.sm, marginTop: spacing.lg },
  stats: { flexDirection: 'row', gap: spacing.md, marginTop: spacing.lg },
  statCard: { flex: 1, padding: spacing.md },
  stat: { alignItems: 'center' },
  list: { gap: spacing.md },
});
