import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import AppText from './AppText';

/** Single-select, horizontally scrolling chip row. `options`: [{ value, label }]. */
export default function FilterChips({ label, options, selected, onSelect }) {
  return (
    <View style={styles.wrapper}>
      {label ? (
        <AppText variant="label" color={colors.textMuted} style={styles.label}>
          {label.toUpperCase()}
        </AppText>
      ) : null}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.row}
        keyboardShouldPersistTaps="handled"
      >
        {options.map((option) => {
          const active = option.value === selected;
          return (
            <Pressable
              key={String(option.value)}
              onPress={() => onSelect(option.value)}
              accessibilityRole="button"
              accessibilityState={{ selected: active }}
              style={[styles.chip, active && styles.chipActive]}
            >
              <AppText
                variant="bodyStrong"
                color={active ? colors.textOnPrimary : colors.textSecondary}
              >
                {option.label}
              </AppText>
            </Pressable>
          );
        })}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { marginTop: spacing.sm },
  label: { marginBottom: spacing.xs, paddingHorizontal: spacing.lg },
  row: { paddingHorizontal: spacing.lg, gap: spacing.sm },
  chip: {
    minHeight: 36,
    paddingHorizontal: spacing.md,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
});
