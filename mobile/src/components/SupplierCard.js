import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import { formatPercent } from '../utils/formatters';
import AppCard from './AppCard';
import AppText from './AppText';
import StatusBadge from './StatusBadge';

export function scoreColor(score) {
  if (score === null || score === undefined) return colors.textMuted;
  if (score >= 85) return colors.success;
  if (score >= 70) return colors.warning;
  return colors.error;
}

export default function SupplierCard({ supplier, onPress }) {
  return (
    <AppCard
      onPress={onPress}
      accessibilityLabel={`${supplier.name}, ${
        supplier.qualityRating === null
          ? 'not rated'
          : `quality rating ${supplier.qualityRating} percent`
      }`}
    >
      <View style={styles.top}>
        <View style={styles.titles}>
          <AppText variant="h3" numberOfLines={2}>
            {supplier.name}
          </AppText>
          <AppText variant="caption" color={colors.primary} style={styles.code}>
            {supplier.supplierCode}
          </AppText>
        </View>
        <StatusBadge type="supplier" value={supplier.status} />
      </View>

      <View style={styles.location}>
        <MaterialCommunityIcons name="map-marker-outline" size={16} color={colors.textMuted} />
        <AppText
          variant="body"
          color={colors.textSecondary}
          numberOfLines={1}
          style={styles.locationText}
        >
          {supplier.location || 'Location not set'}
        </AppText>
      </View>

      <View style={styles.scoreRow}>
        <AppText variant="caption" color={colors.textMuted}>
          Quality Rating
        </AppText>
        <AppText variant="bodyStrong" color={scoreColor(supplier.qualityRating)}>
          {supplier.qualityRating === null ? 'Not rated' : formatPercent(supplier.qualityRating)}
        </AppText>
      </View>
      <View style={styles.track}>
        <View
          style={[
            styles.fill,
            {
              width: `${supplier.qualityRating ?? 0}%`,
              backgroundColor: scoreColor(supplier.qualityRating),
            },
          ]}
        />
      </View>

      <View style={styles.footer}>
        <MaterialCommunityIcons name="clipboard-alert-outline" size={16} color={colors.textMuted} />
        <AppText variant="body" color={colors.textSecondary}>
          Open Issues:{' '}
        </AppText>
        <AppText variant="bodyStrong">{supplier.openIssues}</AppText>
      </View>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  top: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: spacing.md,
  },
  titles: { flex: 1 },
  code: { marginTop: 2, fontWeight: '600' },
  location: { flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: spacing.sm },
  locationText: { flex: 1 },
  scoreRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: spacing.md,
    marginBottom: 6,
  },
  track: {
    height: 6,
    borderRadius: radius.pill,
    backgroundColor: colors.neutralLight,
    overflow: 'hidden',
  },
  fill: { height: '100%', borderRadius: radius.pill },
  footer: { flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: spacing.md },
});
