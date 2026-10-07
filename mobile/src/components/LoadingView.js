import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import AppText from './AppText';

export default function LoadingView({ message = 'Loading…', style }) {
  return (
    <View
      style={[styles.container, style]}
      accessibilityRole="progressbar"
      accessibilityLabel={message}
    >
      <ActivityIndicator size="large" color={colors.primary} />
      <AppText variant="body" color={colors.textSecondary} style={styles.message}>
        {message}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: spacing.xl },
  message: { marginTop: spacing.md },
});
