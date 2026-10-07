import { Pressable, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, shadow, spacing } from '../constants/layout';

/** Surface container. Becomes pressable (with ripple) when `onPress` is given. */
export default function AppCard({ children, onPress, style, padded = true, accessibilityLabel }) {
  const cardStyle = [styles.card, padded && styles.padded, style];

  if (!onPress) {
    return <View style={cardStyle}>{children}</View>;
  }

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      onPress={onPress}
      android_ripple={{ color: colors.primaryLight }}
      style={({ pressed }) => [...cardStyle, pressed && styles.pressed]}
    >
      {children}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.divider,
    overflow: 'hidden',
    ...shadow,
  },
  padded: { padding: spacing.lg },
  pressed: { backgroundColor: colors.surfaceMuted },
});
