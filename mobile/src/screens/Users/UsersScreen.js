import { useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppText from '../../components/AppText';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import FilterChips from '../../components/FilterChips';
import LoadingView from '../../components/LoadingView';
import ScreenContainer from '../../components/ScreenContainer';
import SearchBar from '../../components/SearchBar';
import UserCard from '../../components/UserCard';
import { colors } from '../../constants/colors';
import { sizes, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { ROLES, toOptions } from '../../constants/status';
import { useAsync } from '../../hooks/useAsync';
import { useDebouncedValue } from '../../hooks/useDebouncedValue';
import { useReloadOnFocus } from '../../hooks/useReloadOnFocus';
import { getUsers } from '../../services/dataService';

const ROLE_OPTIONS = [{ value: 'ALL', label: 'All' }, ...toOptions(ROLES)];

export default function UsersScreen({ navigation }) {
  const [query, setQuery] = useState('');
  const [role, setRole] = useState('ALL');
  const search = useDebouncedValue(query.trim(), 400);

  const { data, loading, error, reload, refresh, refreshing } = useAsync(
    () => getUsers({ search, role: role === 'ALL' ? undefined : role }),
    `${search}|${role}`,
  );
  useReloadOnFocus(reload);

  const hasFilters = Boolean(query) || role !== 'ALL';
  const clearFilters = () => {
    setQuery('');
    setRole('ALL');
  };

  if (loading && !data) return <LoadingView message="Loading users…" />;
  if (error && !data) return <ErrorView error={error} onRetry={reload} />;

  const users = data ?? [];

  return (
    <ScreenContainer scroll={false}>
      <View style={styles.controls}>
        <SearchBar
          value={query}
          onChangeText={setQuery}
          placeholder="Search name, email or company"
        />
      </View>
      <FilterChips label="Role" options={ROLE_OPTIONS} selected={role} onSelect={setRole} />
      <View style={styles.countRow}>
        <AppText variant="caption" color={colors.textMuted}>
          {loading ? 'Searching…' : `${users.length} ${users.length === 1 ? 'user' : 'users'}`}
        </AppText>
        <AppButton
          title="Add User"
          icon="plus"
          compact
          onPress={() => navigation.navigate(ROUTES.USER_FORM)}
        />
      </View>
      {error ? (
        <ErrorView error={error} onRetry={reload} style={styles.inlineError} />
      ) : (
        <FlatList
          data={users}
          keyExtractor={(item) => String(item.id)}
          renderItem={({ item }) => (
            <UserCard
              user={item}
              onPress={() => navigation.navigate(ROUTES.USER_FORM, { userId: item.id })}
            />
          )}
          ItemSeparatorComponent={() => <View style={styles.separator} />}
          ListEmptyComponent={
            <EmptyState
              icon="account-search-outline"
              title="No users found"
              message={
                hasFilters
                  ? 'No users match the current search or filter.'
                  : 'There are no users yet.'
              }
              actionLabel={hasFilters ? 'Clear filters' : undefined}
              onAction={hasFilters ? clearFilters : undefined}
            />
          }
          contentContainerStyle={styles.listContent}
          keyboardShouldPersistTaps="handled"
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={refresh} colors={[colors.primary]} />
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
});
