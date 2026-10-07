import { useState } from 'react';
import { ActivityIndicator, FlatList, RefreshControl, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppText from '../../components/AppText';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import FilterChips from '../../components/FilterChips';
import IssueCard from '../../components/IssueCard';
import LoadingView from '../../components/LoadingView';
import ScreenContainer from '../../components/ScreenContainer';
import SearchBar from '../../components/SearchBar';
import { colors } from '../../constants/colors';
import { config } from '../../constants/config';
import { sizes, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { ISSUE_STATUS, SEVERITY, toOptions } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { useDebouncedValue } from '../../hooks/useDebouncedValue';
import { usePagedQuery } from '../../hooks/usePagedQuery';
import { useReloadOnFocus } from '../../hooks/useReloadOnFocus';
import { getQualityIssues } from '../../services/dataService';
import { canCreateIssues } from '../../utils/permissions';

const SEVERITY_OPTIONS = [{ value: 'ALL', label: 'All' }, ...toOptions(SEVERITY)];
const STATUS_OPTIONS = [{ value: 'ALL', label: 'All' }, ...toOptions(ISSUE_STATUS)];

export default function QualityIssuesScreen({ navigation, route }) {
  const { user } = useAuth();
  const [query, setQuery] = useState('');
  const [severity, setSeverity] = useState('ALL');
  const [status, setStatus] = useState('ALL');
  const search = useDebouncedValue(query.trim(), 400);

  // The dashboard summary cards deep-link here with a status / severity filter.
  const requestedAt = route.params?.requestedAt;
  const [appliedRequest, setAppliedRequest] = useState(null);
  if (requestedAt && requestedAt !== appliedRequest) {
    setAppliedRequest(requestedAt);
    setStatus(route.params?.status ?? 'ALL');
    setSeverity(route.params?.severity ?? 'ALL');
    setQuery('');
  }

  // Filtering, searching and pagination all happen on the server.
  const list = usePagedQuery(
    (page) =>
      getQualityIssues({
        page,
        limit: config.issuesPageSize,
        search,
        status: status === 'ALL' ? undefined : status,
        severity: severity === 'ALL' ? undefined : severity,
      }),
    `${search}|${status}|${severity}`,
  );
  useReloadOnFocus(list.reload);

  const hasFilters = Boolean(query) || severity !== 'ALL' || status !== 'ALL';
  const clearFilters = () => {
    setQuery('');
    setSeverity('ALL');
    setStatus('ALL');
  };

  const firstLoad = list.loading && list.items.length === 0;
  if (firstLoad && !hasFilters) return <LoadingView message="Loading quality issues…" />;
  if (list.error && list.items.length === 0 && !hasFilters) {
    return <ErrorView error={list.error} onRetry={list.reload} />;
  }

  const renderFooter = () => {
    if (list.loadingMore) return <ActivityIndicator color={colors.primary} style={styles.footer} />;
    if (list.moreError) {
      return (
        <View style={styles.footer}>
          <AppText variant="caption" color={colors.error}>
            {list.moreError.message}
          </AppText>
          <AppButton title="Retry" compact variant="outline" onPress={list.loadMore} />
        </View>
      );
    }
    return null;
  };

  return (
    <ScreenContainer scroll={false} hasTabBar>
      <View style={styles.controls}>
        <SearchBar
          value={query}
          onChangeText={setQuery}
          placeholder="Search number, title, part or supplier"
        />
      </View>
      <FilterChips
        label="Severity"
        options={SEVERITY_OPTIONS}
        selected={severity}
        onSelect={setSeverity}
      />
      <FilterChips label="Status" options={STATUS_OPTIONS} selected={status} onSelect={setStatus} />
      <View style={styles.countRow}>
        <AppText variant="caption" color={colors.textMuted}>
          {list.loading ? 'Loading…' : `${list.total} ${list.total === 1 ? 'issue' : 'issues'}`}
        </AppText>
        {canCreateIssues(user) ? (
          <AppButton
            title="New Issue"
            icon="plus"
            compact
            onPress={() => navigation.navigate(ROUTES.ISSUE_FORM)}
          />
        ) : null}
      </View>

      {list.error && list.items.length === 0 ? (
        <ErrorView error={list.error} onRetry={list.reload} style={styles.inlineError} />
      ) : list.loading && list.items.length === 0 ? (
        <LoadingView message="Searching…" />
      ) : (
        <FlatList
          data={list.items}
          keyExtractor={(item) => String(item.id)}
          renderItem={({ item }) => (
            <IssueCard
              issue={item}
              onPress={() => navigation.navigate(ROUTES.ISSUE_DETAILS, { issueId: item.id })}
            />
          )}
          ItemSeparatorComponent={() => <View style={styles.separator} />}
          ListEmptyComponent={
            <EmptyState
              icon="clipboard-search-outline"
              title="No quality issues found"
              message={
                hasFilters
                  ? 'No issues match the current search or filters.'
                  : 'There are no quality issues yet.'
              }
              actionLabel={hasFilters ? 'Clear filters' : undefined}
              onAction={hasFilters ? clearFilters : undefined}
            />
          }
          ListFooterComponent={renderFooter}
          onEndReached={list.loadMore}
          onEndReachedThreshold={0.4}
          contentContainerStyle={styles.listContent}
          keyboardShouldPersistTaps="handled"
          refreshControl={
            <RefreshControl
              refreshing={list.refreshing}
              onRefresh={list.refresh}
              colors={[colors.primary]}
            />
          }
        />
      )}
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  controls: { paddingHorizontal: spacing.lg, paddingTop: spacing.md },
  countRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.lg,
    marginTop: spacing.md,
    marginBottom: spacing.sm,
    minHeight: 40,
  },
  inlineError: { flex: 1 },
  listContent: {
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.xl,
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
  },
  separator: { height: spacing.md },
  footer: { paddingVertical: spacing.lg, alignItems: 'center', gap: spacing.sm },
});
