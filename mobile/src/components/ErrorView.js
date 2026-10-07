import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import { CONNECTION_ERROR_MESSAGE } from '../services/api';
import AppButton from './AppButton';
import AppText from './AppText';

/** Full-area error state with a retry button. Accepts an ApiError (or any Error). */
export default function ErrorView({ error, onRetry, style }) {
  const isConnection = error?.isConnectionError ?? false;
  const message = isConnection
    ? CONNECTION_ERROR_MESSAGE
    : (error?.message ?? 'Something went wrong.');

  return (
    <View style={[styles.container, style]} accessibilityRole="alert">
      <MaterialCommunityIcons
        name={isConnection ? 'cloud-off-outline' : 'alert-circle-outline'}
        size={52}
        color={colors.error}
      />
      <AppText variant="body" color={colors.textSecondary} style={styles.message}>
        {message}
      </AppText>
      {onRetry ? (
        <AppButton
          title="Try Again"
          icon="refresh"
          onPress={onRetry}
          variant="outline"
          compact
          style={styles.retry}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: spacing.xl },
  message: { marginTop: spacing.md, textAlign: 'center' },
  retry: { marginTop: spacing.lg, minWidth: 140 },
});
