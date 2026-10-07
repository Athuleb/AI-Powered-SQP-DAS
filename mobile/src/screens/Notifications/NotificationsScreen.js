import { FlatList, RefreshControl, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import IconBadge from '../../components/IconBadge';
import LoadingView from '../../components/LoadingView';
import ScreenContainer from '../../components/ScreenContainer';
import { colors } from '../../constants/colors';
import { radius, sizes, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { useAsync } from '../../hooks/useAsync';
import { getNotifications, markNotificationsRead } from '../../services/dataService';
import { formatDateTime } from '../../utils/formatters';

const TYPE_STYLES = {
  ISSUE_ASSIGNED: { icon: 'clipboard-account-outline', tone: 'info', route: ROUTES.ISSUE_DETAILS },
  AI_COMPLETED: { icon: 'robot-outline', tone: 'primary', route: ROUTES.ISSUE_DETAILS },
  SCAR_READY: { icon: 'file-document-edit-outline', tone: 'success', route: ROUTES.SCAR },
  EIGHT_D_APPROVAL: { icon: 'check-decagram-outline', tone: 'orange', route: ROUTES.EIGHT_D },
  ACTION_OVERDUE: { icon: 'alarm-light-outline', tone: 'error', route: ROUTES.CORRECTIVE_ACTION },
};

export default function NotificationsScreen({ navigation }) {
  const { data, loading, error, reload, refresh, refreshing } = useAsync(getNotifications);

  if (loading && !data) return <LoadingView message="Loading notifications…" />;
  if (error && !data) return <ErrorView error={error} onRetry={reload} />;

  const items = data ?? [];
  const unreadIds = items.filter((item) => !item.read).map((item) => item.id);

  const markRead = async (ids) => {
    await markNotificationsRead(ids);
    reload({ silent: true });
  };

  const open = (item) => {
    if (!item.read) markRead([item.id]);
    const target = TYPE_STYLES[item.type]?.route ?? ROUTES.ISSUE_DETAILS;
    navigation.navigate(target, { issueId: item.issueId });
  };

  return (
    <ScreenContainer scroll={false}>
      <View style={styles.toolbar}>
        <AppText variant="bodyStrong" color={colors.textSecondary}>
          {unreadIds.length > 0 ? `${unreadIds.length} unread` : 'All caught up'}
        </AppText>
        <AppButton
          title="Mark all as read"
          variant="ghost"
          compact
          disabled={unreadIds.length === 0}
          onPress={() => markRead(unreadIds)}
        />
      </View>
      <FlatList
        data={items}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => {
          const style = TYPE_STYLES[item.type] ?? TYPE_STYLES.ISSUE_ASSIGNED;
          const isUnread = !item.read;
          return (
            <AppCard
              onPress={() => open(item)}
              accessibilityLabel={`${item.title}. ${item.message}`}
            >
              <View style={styles.row}>
                <IconBadge icon={style.icon} tone={style.tone} size={42} />
                <View style={styles.text}>
                  <AppText variant={isUnread ? 'bodyStrong' : 'body'}>{item.title}</AppText>
                  <AppText variant="body" color={colors.textSecondary}>
                    {item.message}
                  </AppText>
                  <AppText variant="caption" color={colors.textMuted} style={styles.time}>
                    {formatDateTime(item.createdAt)}
                  </AppText>
                </View>
                {isUnread ? <View style={styles.dot} /> : null}
              </View>
            </AppCard>
          );
        }}
        ItemSeparatorComponent={() => <View style={styles.separator} />}
        ListEmptyComponent={
          <EmptyState
            icon="bell-check-outline"
            title="No notifications"
            message="You're all caught up."
          />
        }
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={refresh} colors={[colors.primary]} />
        }
      />
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  toolbar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.lg,
    paddingTop: spacing.md,
    paddingBottom: spacing.xs,
  },
  listContent: {
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.xl,
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
  },
  separator: { height: spacing.md },
  row: { flexDirection: 'row', gap: spacing.md },
  text: { flex: 1, gap: 2 },
  time: { marginTop: spacing.xs },
  dot: {
    width: 10,
    height: 10,
    borderRadius: radius.pill,
    backgroundColor: colors.primary,
    marginTop: 6,
  },
});
