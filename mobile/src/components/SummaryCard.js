import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import AppCard from './AppCard';
import AppText from './AppText';
import IconBadge from './IconBadge';

/** KPI tile used on the dashboard. */
export default function SummaryCard({ label, value, icon, tone, onPress, style }) {
  return (
    <AppCard
      onPress={onPress}
      style={[styles.card, style]}
      accessibilityLabel={`${label}: ${value}`}
    >
      <IconBadge icon={icon} tone={tone} size={36} />
      <View style={styles.text}>
        <AppText variant="display">{value}</AppText>
        <AppText variant="caption" color={colors.textSecondary} numberOfLines={1}>
          {label}
        </AppText>
      </View>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  card: { flexGrow: 1, flexBasis: '45%', gap: spacing.md },
  text: { gap: 2 },
});
