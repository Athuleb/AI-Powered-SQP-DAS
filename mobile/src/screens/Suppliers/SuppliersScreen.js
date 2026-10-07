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
import SupplierCard from '../../components/SupplierCard';
import { colors } from '../../constants/colors';
import { sizes, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { SUPPLIER_STATUS, toOptions } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { useAsync } from '../../hooks/useAsync';
import { useDebouncedValue } from '../../hooks/useDebouncedValue';
import { useReloadOnFocus } from '../../hooks/useReloadOnFocus';
import { getSuppliers } from '../../services/dataService';
import { canManageSuppliers } from '../../utils/permissions';

const STATUS_OPTIONS = [{ value: 'ALL', label: 'All' }, ...toOptions(SUPPLIER_STATUS)];

export default function SuppliersScreen({ navigation }) {
  const { user } = useAuth();
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('ALL');
  const search = useDebouncedValue(query.trim(), 400);

  // Search and status filtering happen on the server.
  const { data, loading, error, reload, refresh, refreshing } = useAsync(
    () => getSuppliers({ search, status: status === 'ALL' ? undefined : status }),
    `${search}|${status}`,
  );
  useReloadOnFocus(reload);

  const hasFilters = Boolean(query) || status !== 'ALL';
  const clearFilters = () => {
    setQuery('');
    setStatus('ALL');
  };

  // Full-screen states only before the first successful load; afterwards the
  // list stays visible while a new search is running.
  if (loading && !data) return <LoadingView message="Loading suppliers…" />;
  if (error && !data) return <ErrorView error={error} onRetry={reload} />;

  const suppliers = data ?? [];

  return (
    <ScreenContainer scroll={false} hasTabBar>
      <View style={styles.controls}>
        <SearchBar
          value={query}
          onChangeText={setQuery}
          placeholder="Search name, code or location"
        />
      </View>
      <FilterChips options={STATUS_OPTIONS} selected={status} onSelect={setStatus} />
      <View style={styles.countRow}>
        <AppText variant="caption" color={colors.textMuted}>
          {loading
            ? 'Searching…'
            : `${suppliers.length} ${suppliers.length === 1 ? 'supplier' : 'suppliers'}`}
        </AppText>
        {canManageSuppliers(user) ? (
          <AppButton
            title="Add Supplier"
            icon="plus"
            compact
            onPress={() => navigation.navigate(ROUTES.SUPPLIER_FORM)}
          />
        ) : null}
      </View>
      {error ? (
        <ErrorView error={error} onRetry={reload} style={styles.inlineError} />
      ) : (
        <FlatList
          data={suppliers}
          keyExtractor={(item) => String(item.id)}
          renderItem={({ item }) => (
            <SupplierCard
              supplier={item}
              onPress={() => navigation.navigate(ROUTES.SUPPLIER_DETAILS, { supplierId: item.id })}
            />
          )}
          ItemSeparatorComponent={() => <View style={styles.separator} />}
          ListEmptyComponent={
            <EmptyState
              icon="factory"
              title="No suppliers found"
              message={
                hasFilters
                  ? 'No suppliers match the current search or filter.'
                  : 'There are no suppliers yet.'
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
