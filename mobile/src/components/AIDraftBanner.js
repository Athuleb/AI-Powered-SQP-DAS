import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import AppCard from './AppCard';
import AppText from './AppText';
import StatusBadge from './StatusBadge';

/** Shows the AI-draft state of a report. Phase 1 is always "Pending". */
export default function AIDraftBanner({ title, subtitle = 'AI generation arrives in Phase 5.' }) {
  return (
    <AppCard style={styles.card}>
      <View style={styles.row}>
        <MaterialCommunityIcons name="robot-outline" size={28} color={colors.primary} />
        <View style={styles.text}>
          <AppText variant="h3">{title}</AppText>
          <AppText variant="caption" color={colors.textSecondary}>
            {subtitle}
          </AppText>
        </View>
      </View>
      <View style={styles.badges}>
        <StatusBadge label="AI Draft" tone="primary" />
        <StatusBadge label="Pending" tone="warning" />
      </View>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  card: { marginBottom: spacing.lg },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  text: { flex: 1 },
  badges: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.md },
});
