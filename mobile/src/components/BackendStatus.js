import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { Animated, Modal, Pressable, StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import { BACKEND_STATUS, useBackendStatus } from '../hooks/useBackendStatus';
import { BACKEND_KIND } from '../services/backendConnection';
import { formatDateTime } from '../utils/formatters';
import AppButton from './AppButton';
import AppCard from './AppCard';
import AppText from './AppText';
import InfoRow from './InfoRow';

const KIND_META = {
  [BACKEND_KIND.LOCAL]: {
    label: 'LOCAL SERVER',
    color: colors.success,
    icon: 'desktop-classic',
  },
  [BACKEND_KIND.CLOUD]: {
    label: 'CLOUD SERVER',
    color: colors.info,
    icon: 'cloud-outline',
  },
  [BACKEND_KIND.NONE]: {
    label: 'SERVER DISCONNECTED',
    color: colors.error,
    icon: 'alert-circle-outline',
  },
};

function kindMeta(kind, checking) {
  if (checking && kind === BACKEND_KIND.NONE) {
    return { label: 'Checking…', color: colors.textMuted, icon: 'lan-pending' };
  }
  return KIND_META[kind] ?? KIND_META[BACKEND_KIND.NONE];
}

function connectionLabel(status) {
  if (status === BACKEND_STATUS.CHECKING) return 'Checking';
  if (status === BACKEND_STATUS.DISCONNECTED) return 'Disconnected';
  if (status === BACKEND_STATUS.DEGRADED) return 'Connected (degraded)';
  return 'Connected';
}

function backendName(kind) {
  if (kind === BACKEND_KIND.LOCAL) return 'Local';
  if (kind === BACKEND_KIND.CLOUD) return 'Cloud';
  return 'Disconnected';
}

function StatusDot({ color }) {
  return <View style={[styles.dot, { backgroundColor: color }]} />;
}

function DetailsPanel({ visible, monitor, onClose }) {
  const { kind, status, baseUrl, lastSuccessAt, check, checking } = monitor;
  const meta = kindMeta(kind, checking);

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable
        style={styles.overlay}
        onPress={onClose}
        accessibilityLabel="Close backend details"
      >
        <View style={styles.panel}>
          <View style={styles.panelHeader}>
            <MaterialCommunityIcons name={meta.icon} size={22} color={meta.color} />
            <AppText variant="h3">{meta.label}</AppText>
          </View>
          <InfoRow label="Current backend" value={backendName(kind)} />
          <InfoRow label="Backend URL" value={kind === BACKEND_KIND.NONE ? '—' : baseUrl} />
          <InfoRow label="Connection" value={connectionLabel(status)} />
          <InfoRow
            label="Last connected"
            value={lastSuccessAt ? formatDateTime(lastSuccessAt) : '—'}
            last
          />
          {kind === BACKEND_KIND.NONE ? (
            <AppText variant="caption" color={colors.textSecondary} style={styles.help}>
              Unable to reach the local or cloud server. Check your network, then retry.
            </AppText>
          ) : null}
          <AppButton
            title="Retry Connection"
            onPress={check}
            loading={checking}
            disabled={checking}
            style={styles.retry}
          />
          <AppButton title="Close" variant="ghost" onPress={onClose} />
        </View>
      </Pressable>
    </Modal>
  );
}

/**
 * Compact local / cloud / disconnected indicator.
 * Tap opens connection details and a manual retry action.
 */
export default function BackendStatus({ monitor, variant = 'card', light = false, style }) {
  const shared = useBackendStatus();
  const state = monitor ?? shared;
  const { kind, status, health, check, checking } = state;
  const meta = kindMeta(kind, checking || status === BACKEND_STATUS.CHECKING);
  const [open, setOpen] = useState(false);
  const opacity = useMemo(() => new Animated.Value(1), []);

  useEffect(() => {
    opacity.setValue(0.35);
    Animated.timing(opacity, { toValue: 1, duration: 220, useNativeDriver: true }).start();
  }, [kind, status, opacity]);

  const openDetails = () => setOpen(true);

  const chip = (
    <Animated.View style={[styles.chip, light && styles.chipLight, { opacity }]}>
      <StatusDot color={meta.color} />
      <MaterialCommunityIcons
        name={meta.icon}
        size={14}
        color={light ? colors.textOnPrimary : meta.color}
      />
      <AppText
        variant="badge"
        color={light ? colors.textOnPrimary : meta.color}
        numberOfLines={1}
        style={styles.chipLabel}
      >
        {meta.label}
      </AppText>
    </Animated.View>
  );

  const details = <DetailsPanel visible={open} monitor={state} onClose={() => setOpen(false)} />;

  if (variant === 'header') {
    return (
      <>
        <Pressable
          onPress={openDetails}
          hitSlop={8}
          accessibilityRole="button"
          accessibilityLabel={`${meta.label}. Tap for connection details.`}
          style={style}
        >
          {chip}
        </Pressable>
        {details}
      </>
    );
  }

  if (variant === 'inline') {
    return (
      <>
        <Pressable
          onPress={openDetails}
          hitSlop={8}
          accessibilityRole="button"
          accessibilityLabel={`${meta.label}. Tap for connection details.`}
          style={[styles.inline, style]}
        >
          {chip}
        </Pressable>
        {details}
      </>
    );
  }

  return (
    <>
      <AppCard
        onPress={openDetails}
        style={style}
        accessibilityLabel={`${meta.label}. Tap for connection details.`}
      >
        <AppText variant="label" color={colors.textMuted}>
          BACKEND STATUS
        </AppText>
        <View style={styles.cardRow}>{chip}</View>
        {health?.version ? (
          <AppText variant="caption" color={colors.textMuted} style={styles.meta}>
            {health.service} · v{health.version}
          </AppText>
        ) : null}
        {status === BACKEND_STATUS.DISCONNECTED ? (
          <AppText variant="caption" color={colors.textSecondary} style={styles.meta}>
            Unable to connect to server. Tap for details or retry.
          </AppText>
        ) : null}
        {status === BACKEND_STATUS.DISCONNECTED ? (
          <AppButton
            title="Retry Connection"
            variant="outline"
            onPress={check}
            loading={checking}
            disabled={checking}
            style={styles.cardRetry}
          />
        ) : null}
      </AppCard>
      {details}
    </>
  );
}

const styles = StyleSheet.create({
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: spacing.sm,
    paddingVertical: 6,
    borderRadius: radius.pill,
    backgroundColor: colors.surface,
    maxWidth: 188,
  },
  chipLight: {
    backgroundColor: 'rgba(255,255,255,0.16)',
  },
  chipLabel: { flexShrink: 1 },
  dot: { width: 8, height: 8, borderRadius: radius.pill },
  inline: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: spacing.sm,
  },
  cardRow: { marginTop: spacing.sm, alignItems: 'flex-start' },
  meta: { marginTop: spacing.sm },
  cardRetry: { marginTop: spacing.md },
  overlay: {
    flex: 1,
    backgroundColor: colors.overlay,
    justifyContent: 'center',
    padding: spacing.lg,
  },
  panel: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  panelHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    marginBottom: spacing.sm,
  },
  help: { marginTop: spacing.sm },
  retry: { marginTop: spacing.lg, marginBottom: spacing.sm },
});
