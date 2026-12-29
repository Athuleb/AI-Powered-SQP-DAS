import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import { useCallback } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import BackendStatus from '../../components/BackendStatus';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import IconBadge from '../../components/IconBadge';
import IssueCard from '../../components/IssueCard';
import LoadingView from '../../components/LoadingView';
import ScreenContainer from '../../components/ScreenContainer';
import SectionHeader from '../../components/SectionHeader';
import SummaryCard from '../../components/SummaryCard';
import { colors } from '../../constants/colors';
import { radius, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { ROLES } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { useAsync } from '../../hooks/useAsync';
import { useBackendStatus } from '../../hooks/useBackendStatus';
import { useReloadOnFocus } from '../../hooks/useReloadOnFocus';
import { getDashboard, getNotifications } from '../../services/dataService';
import { getGreeting } from '../../utils/formatters';
import { canCreateIssues, canManageUsers } from '../../utils/permissions';

function QuickAction({ icon, label, tone, onPress }) {
  return (
    <AppCard onPress={onPress} style={styles.action} accessibilityLabel={label}>
      <IconBadge icon={icon} tone={tone} size={40} />
      <AppText variant="bodyStrong" style={styles.actionLabel}>
        {label}
      </AppText>
    </AppCard>
  );
}

export default function DashboardScreen({ navigation }) {
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const backend = useBackendStatus();
  const dashboard = useAsync(getDashboard);
  const notifications = useAsync(getNotifications);

  // Refresh the unread badge when returning from the notifications screen.
  useReloadOnFocus(dashboard.reload); // pick up issues created / changed elsewhere
  const reloadNotifications = notifications.reload;
  useFocusEffect(
    useCallback(() => {
      reloadNotifications({ silent: true });
    }, [reloadNotifications]),
  );

  const unreadCount = (notifications.data ?? []).filter((item) => !item.read).length;

  const refreshAll = async () => {
    await Promise.all([dashboard.refresh(), backend.check()]);
  };

  const openIssues = (filters = {}) =>
    navigation.navigate(ROUTES.ISSUES, { ...filters, requestedAt: Date.now() });
  const openSuppliers = () => navigation.navigate(ROUTES.SUPPLIERS);

  const renderBody = () => {
    if (dashboard.loading && !dashboard.data) return <LoadingView message="Loading dashboard…" />;
    if (dashboard.error && !dashboard.data) {
      return <ErrorView error={dashboard.error} onRetry={dashboard.reload} />;
    }

    const { stats, recentIssues } = dashboard.data;
    return (
      <>
        <View style={styles.grid}>
          <SummaryCard
            label="Total Suppliers"
            value={stats.totalSuppliers}
            icon="factory"
            tone="primary"
            onPress={openSuppliers}
          />
          <SummaryCard
            label="Active Suppliers"
            value={stats.activeSuppliers}
            icon="check-circle-outline"
            tone="success"
            onPress={openSuppliers}
          />
          <SummaryCard
            label="Open Issues"
            value={stats.openIssues}
            icon="alert-circle-outline"
            tone="info"
            onPress={() => openIssues({ status: 'OPEN' })}
          />
          <SummaryCard
            label="Under Review"
            value={stats.underReview}
            icon="clipboard-search-outline"
            tone="warning"
            onPress={() => openIssues({ status: 'UNDER_REVIEW' })}
          />
          <SummaryCard
            label="Critical Issues"
            value={stats.criticalIssues}
            icon="alert-octagon-outline"
            tone="error"
            onPress={() => openIssues({ severity: 'CRITICAL' })}
          />
          <SummaryCard
            label="Pending Actions"
            value={stats.pendingActions}
            icon="clock-alert-outline"
            tone="orange"
          />
          <SummaryCard
            label="Closed Issues"
            value={stats.closedIssues}
            icon="check-decagram-outline"
            tone="success"
            onPress={() => openIssues({ status: 'CLOSED' })}
          />
          {/* Keeps the odd last card at half width instead of stretching across the row. */}
          <View style={styles.gridSpacer} />
        </View>

        <SectionHeader
          title="Recent Quality Issues"
          actionLabel="View all"
          onActionPress={() => openIssues()}
        />
        {recentIssues.length === 0 ? (
          <EmptyState
            icon="clipboard-check-outline"
            title="No quality issues"
            message="New quality issues will appear here."
          />
        ) : (
          <View style={styles.list}>
            {recentIssues.map((issue) => (
              <IssueCard
                key={issue.id}
                issue={issue}
                onPress={() => navigation.navigate(ROUTES.ISSUE_DETAILS, { issueId: issue.id })}
              />
            ))}
          </View>
        )}

        <SectionHeader title="Quick Actions" />
        <View style={styles.grid}>
          {canCreateIssues(user) ? (
            <QuickAction
              icon="plus-circle-outline"
              label="New Quality Issue"
              tone="primary"
              onPress={() => navigation.navigate(ROUTES.ISSUE_FORM)}
            />
          ) : null}
          {canManageUsers(user) ? (
            <QuickAction
              icon="account-group-outline"
              label="Manage Users"
              tone="warning"
              onPress={() => navigation.navigate(ROUTES.USERS)}
            />
          ) : null}
          <QuickAction
            icon="cloud-upload-outline"
            label="Upload Document"
            tone="info"
            onPress={() => navigation.navigate(ROUTES.DOCUMENTS)}
          />
          <QuickAction
            icon="robot-outline"
            label="AI Analysis"
            tone="primary"
            onPress={() => navigation.navigate(ROUTES.AI_ANALYSIS)}
          />
          <QuickAction
            icon="file-chart-outline"
            label="Create Report"
            tone="success"
            onPress={() => navigation.navigate(ROUTES.REPORTS)}
          />
        </View>

        <SectionHeader title="System" />
        <BackendStatus monitor={backend} />
      </>
    );
  };

  return (
    <View style={styles.root}>
      <View style={[styles.header, { paddingTop: insets.top + spacing.md }]}>
        <View style={styles.headerText}>
          <AppText variant="body" color={colors.textOnPrimaryMuted}>
            {getGreeting()}
          </AppText>
          <AppText variant="h1" color={colors.textOnPrimary} numberOfLines={1}>
            {user?.fullName}
          </AppText>
          <AppText variant="caption" color={colors.textOnPrimaryMuted} numberOfLines={1}>
            {[ROLES[user?.role]?.label ?? user?.role, user?.supplierName ?? user?.companyName]
              .filter(Boolean)
              .join(' · ')}
          </AppText>
        </View>
        <BackendStatus variant="header" light />
        <Pressable
          onPress={() => navigation.navigate(ROUTES.NOTIFICATIONS)}
          style={styles.bell}
          hitSlop={8}
          accessibilityRole="button"
          accessibilityLabel={`Notifications, ${unreadCount} unread`}
        >
          <MaterialCommunityIcons name="bell-outline" size={26} color={colors.textOnPrimary} />
          {unreadCount > 0 ? (
            <View style={styles.bellBadge}>
              <AppText variant="badge" color={colors.textOnPrimary}>
                {unreadCount}
              </AppText>
            </View>
          ) : null}
        </Pressable>
      </View>

      <ScreenContainer hasTabBar onRefresh={refreshAll} refreshing={dashboard.refreshing}>
        {renderBody()}
      </ScreenContainer>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.primary,
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.lg,
    gap: spacing.md,
  },
  headerText: { flex: 1 },
  bell: {
    width: 44,
    height: 44,
    borderRadius: radius.pill,
    backgroundColor: 'rgba(255,255,255,0.14)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  bellBadge: {
    position: 'absolute',
    top: 2,
    right: 0,
    minWidth: 18,
    height: 18,
    paddingHorizontal: 4,
    borderRadius: radius.pill,
    backgroundColor: colors.error,
    alignItems: 'center',
    justifyContent: 'center',
  },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md },
  gridSpacer: { flexGrow: 1, flexBasis: '45%' },
  list: { gap: spacing.md },
  action: { flexGrow: 1, flexBasis: '45%', gap: spacing.md },
  actionLabel: { flexShrink: 1 },
});
