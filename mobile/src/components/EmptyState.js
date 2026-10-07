import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { spacing } from '../constants/layout';
import AppButton from './AppButton';
import AppText from './AppText';

export default function EmptyState({
  icon = 'tray-remove',
  title,
  message,
  actionLabel,
  onAction,
  style,
}) {
  return (
    <View style={[styles.container, style]}>
      <MaterialCommunityIcons name={icon} size={44} color={colors.textMuted} />
      <AppText variant="h3" style={styles.title}>
        {title}
      </AppText>
      {message ? (
        <AppText variant="body" color={colors.textSecondary} style={styles.message}>
          {message}
        </AppText>
      ) : null}
      {actionLabel && onAction ? (
        <AppButton
          title={actionLabel}
          onPress={onAction}
          variant="outline"
          compact
          style={styles.action}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { alignItems: 'center', paddingVertical: spacing.xxl, paddingHorizontal: spacing.xl },
  title: { marginTop: spacing.md, textAlign: 'center' },
  message: { marginTop: spacing.xs, textAlign: 'center' },
  action: { marginTop: spacing.lg },
});
