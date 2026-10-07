import { Pressable, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import { BACKEND_STATUS } from '../hooks/useBackendStatus';
import AppCard from './AppCard';
import AppText from './AppText';

const API_STATE = {
  [BACKEND_STATUS.CHECKING]: { label: 'Checking…', color: colors.textMuted },
  [BACKEND_STATUS.CONNECTED]: { label: 'Connected', color: colors.success },
  [BACKEND_STATUS.DEGRADED]: { label: 'Connected', color: colors.success },
  [BACKEND_STATUS.DISCONNECTED]: { label: 'Disconnected', color: colors.error },
};

function databaseState(status) {
  if (status === BACKEND_STATUS.CONNECTED) return { label: 'Connected', color: colors.success };
  if (status === BACKEND_STATUS.DEGRADED) return { label: 'Disconnected', color: colors.error };
  if (status === BACKEND_STATUS.CHECKING) return { label: 'Checking…', color: colors.textMuted };
  return { label: 'Unknown', color: colors.textMuted };
}

function StatusLine({ name, state }) {
  return (
    <View style={styles.line}>
      <AppText variant="body" color={colors.textSecondary}>
        {name}
      </AppText>
      <View style={styles.value}>
        <View style={[styles.dot, { backgroundColor: state.color }]} />
        <AppText variant="bodyStrong" color={state.color}>
          {state.label}
        </AppText>
      </View>
    </View>
  );
}

/**
 * Phase 1 connectivity indicator driven by GET /api/health.
 * `monitor` is the object returned by `useBackendStatus()`.
 * variant "inline" renders a compact single line (used on the login screen).
 */
export default function BackendStatus({ monitor, variant = 'card', light = false, style }) {
  const { status, health, check } = monitor;
  const api = API_STATE[status];

  if (variant === 'inline') {
    return (
      <Pressable
        onPress={check}
        hitSlop={8}
        accessibilityRole="button"
        accessibilityLabel={`Backend status: ${api.label}. Tap to re-check.`}
        style={[styles.inline, style]}
      >
        <AppText variant="caption" color={light ? colors.textOnPrimaryMuted : colors.textSecondary}>
          Backend Status
        </AppText>
        <View style={[styles.dot, { backgroundColor: api.color }]} />
        <AppText
          variant="caption"
          color={light ? colors.textOnPrimary : api.color}
          style={styles.inlineValue}
        >
          {api.label}
        </AppText>
      </Pressable>
    );
  }

  return (
    <AppCard
      onPress={check}
      style={style}
      accessibilityLabel={`Backend status: ${api.label}. Tap to re-check.`}
    >
      <AppText variant="label" color={colors.textMuted}>
        BACKEND STATUS
      </AppText>
      <StatusLine name="API" state={api} />
      <StatusLine name="Database" state={databaseState(status)} />
      {health?.version ? (
        <AppText variant="caption" color={colors.textMuted} style={styles.meta}>
          {health.service} · v{health.version}
        </AppText>
      ) : null}
      {status === BACKEND_STATUS.DISCONNECTED ? (
        <AppText variant="caption" color={colors.textSecondary} style={styles.meta}>
          Unable to connect to server. Tap to retry.
        </AppText>
      ) : null}
    </AppCard>
  );
}

const styles = StyleSheet.create({
  line: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.sm,
  },
  value: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  dot: { width: 10, height: 10, borderRadius: radius.pill },
  meta: { marginTop: spacing.sm },
  inline: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingVertical: spacing.sm,
  },
  inlineValue: { fontWeight: '700' },
});
