import { MaterialCommunityIcons } from '@expo/vector-icons';
import { ActivityIndicator, Pressable, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, sizes, spacing } from '../constants/layout';
import AppText from './AppText';

const VARIANTS = {
  primary: {
    bg: colors.primary,
    fg: colors.textOnPrimary,
    border: colors.primary,
    ripple: colors.primaryDark,
  },
  secondary: {
    bg: colors.primaryLight,
    fg: colors.primary,
    border: colors.primaryLight,
    ripple: '#D3E2F4',
  },
  outline: {
    bg: colors.surface,
    fg: colors.primary,
    border: colors.primary,
    ripple: colors.primaryLight,
  },
  danger: { bg: colors.error, fg: colors.textOnPrimary, border: colors.error, ripple: '#8C1D17' },
  dangerOutline: {
    bg: colors.surface,
    fg: colors.error,
    border: colors.error,
    ripple: colors.errorLight,
  },
  ghost: {
    bg: 'transparent',
    fg: colors.primary,
    border: 'transparent',
    ripple: colors.primaryLight,
  },
};

export default function AppButton({
  title,
  onPress,
  variant = 'primary',
  icon,
  loading = false,
  disabled = false,
  compact = false,
  style,
  accessibilityLabel,
}) {
  const palette = VARIANTS[variant];
  const inactive = disabled || loading;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? title}
      accessibilityState={{ disabled: inactive, busy: loading }}
      disabled={inactive}
      onPress={onPress}
      android_ripple={{ color: palette.ripple }}
      style={({ pressed }) => [
        styles.base,
        compact && styles.compact,
        { backgroundColor: palette.bg, borderColor: palette.border },
        pressed && styles.pressed,
        inactive && styles.inactive,
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={palette.fg} />
      ) : (
        <View style={styles.content}>
          {icon ? <MaterialCommunityIcons name={icon} size={20} color={palette.fg} /> : null}
          <AppText variant="bodyStrong" color={palette.fg} numberOfLines={1} style={styles.title}>
            {title}
          </AppText>
        </View>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    minHeight: sizes.buttonHeight,
    borderRadius: radius.md,
    borderWidth: 1,
    paddingHorizontal: spacing.lg,
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
  compact: { minHeight: 40, paddingHorizontal: spacing.md },
  content: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.sm,
  },
  title: { flexShrink: 1 },
  pressed: { opacity: 0.9 },
  inactive: { opacity: 0.55 },
});
