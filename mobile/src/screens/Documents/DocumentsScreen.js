import { useMemo, useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppText from '../../components/AppText';
import DocumentCard from '../../components/DocumentCard';
import EmptyState from '../../components/EmptyState';
import ErrorView from '../../components/ErrorView';
import FilterChips from '../../components/FilterChips';
import LoadingView from '../../components/LoadingView';
import ScreenContainer from '../../components/ScreenContainer';
import { colors } from '../../constants/colors';
import { PHASES } from '../../constants/config';
import { sizes, spacing } from '../../constants/layout';
import { useAsync } from '../../hooks/useAsync';
import { getDocuments } from '../../services/dataService';
import { showComingSoon } from '../../utils/comingSoon';

const CATEGORIES = [
  { value: 'ALL', label: 'All', match: () => true },
  { value: 'PDF', label: 'PDF', match: (doc) => doc.type === 'PDF' },
  { value: 'Excel', label: 'Excel', match: (doc) => doc.type === 'Excel' },
  { value: 'Word', label: 'Word', match: (doc) => doc.type === 'Word' },
  { value: 'Image', label: 'Images', match: (doc) => doc.type === 'Image' },
  { value: 'Reports', label: 'Reports', match: (doc) => doc.isReport },
];

export default function DocumentsScreen() {
  const { data, loading, error, reload, refresh, refreshing } = useAsync(getDocuments);
  const [category, setCategory] = useState('ALL');

  const documents = useMemo(() => data ?? [], [data]);
  const options = useMemo(
    () =>
      CATEGORIES.map(({ value, label, match }) => ({
        value,
        label: `${label} (${documents.filter(match).length})`,
      })),
    [documents],
  );
  const filtered = useMemo(() => {
    const active = CATEGORIES.find((item) => item.value === category) ?? CATEGORIES[0];
    return documents.filter(active.match);
  }, [documents, category]);

  if (loading && !data) return <LoadingView message="Loading documents…" />;
  if (error && !data) return <ErrorView error={error} onRetry={reload} />;

  return (
    <ScreenContainer scroll={false} hasTabBar>
      <View style={styles.upload}>
        <AppButton
          title="Upload Document"
          icon="cloud-upload-outline"
          onPress={() =>
            showComingSoon(
              'Document upload',
              PHASES.DOCUMENTS,
              'Document upload will be enabled in Phase 3.',
            )
          }
        />
      </View>
      <FilterChips options={options} selected={category} onSelect={setCategory} />
      <AppText variant="caption" color={colors.textMuted} style={styles.count}>
        {filtered.length} {filtered.length === 1 ? 'document' : 'documents'}
      </AppText>

      <FlatList
        data={filtered}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => <DocumentCard document={item} />}
        ItemSeparatorComponent={() => <View style={styles.separator} />}
        ListEmptyComponent={
          <EmptyState
            icon="file-document-outline"
            title="No documents"
            message="No documents in this category yet."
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
  upload: { paddingHorizontal: spacing.lg, paddingTop: spacing.md },
  count: { paddingHorizontal: spacing.lg, marginTop: spacing.md, marginBottom: spacing.sm },
  listContent: {
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.xl,
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
  },
  separator: { height: spacing.md },
});
