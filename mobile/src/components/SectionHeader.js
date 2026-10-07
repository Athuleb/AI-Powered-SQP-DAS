import { Pressable, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import AppText from './AppText';

export default function SectionHeader({ title, subtitle, actionLabel, onActionPress, style }) {
  return (
    <View style={[styles.row, style]}>
      <View style={styles.titles}>
        <AppText variant="h3" accessibilityRole="header">
          {title}
        </AppText>
        {subtitle ? (
          <AppText variant="caption" color={colors.textSecondary}>
            {subtitle}
          </AppText>
        ) : null}
      </View>
      {actionLabel && onActionPress ? (
        <Pressable onPress={onActionPress} hitSlop={10} accessibilityRole="button">
          <AppText variant="bodyStrong" color={colors.primary}>
            {actionLabel}
          </AppText>
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.xl,
    marginBottom: spacing.md,
  },
  titles: { flex: 1, paddingRight: spacing.md },
});
