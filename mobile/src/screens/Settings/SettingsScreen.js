import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useState } from 'react';
import { Alert, Pressable, StyleSheet, Switch, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import BackendStatus from '../../components/BackendStatus';
import InfoRow from '../../components/InfoRow';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import SectionHeader from '../../components/SectionHeader';
import { colors } from '../../constants/colors';
import { config } from '../../constants/config';
import { radius, spacing } from '../../constants/layout';
import { useAuth } from '../../context/AuthContext';
import { useBackendStatus } from '../../hooks/useBackendStatus';
import { showComingSoon } from '../../utils/comingSoon';

const THEMES = ['Light', 'Dark', 'System'];

function SwitchRow({ label, description, value, onValueChange, last }) {
  return (
    <View style={[styles.row, !last && styles.divider]}>
      <View style={styles.rowText}>
        <AppText variant="bodyStrong">{label}</AppText>
        <AppText variant="caption" color={colors.textSecondary}>
          {description}
        </AppText>
      </View>
      <Switch
        value={value}
        onValueChange={onValueChange}
        trackColor={{ false: colors.border, true: colors.primary }}
        thumbColor={colors.surface}
        accessibilityLabel={label}
      />
    </View>
  );
}

function LinkRow({ label, value, onPress, last }) {
  return (
    <Pressable
      onPress={onPress}
      android_ripple={{ color: colors.primaryLight }}
      accessibilityRole="button"
      accessibilityLabel={label}
      style={[styles.row, !last && styles.divider]}
    >
      <AppText variant="bodyStrong" style={styles.rowText}>
        {label}
      </AppText>
      {value ? (
        <AppText variant="body" color={colors.textSecondary}>
          {value}
        </AppText>
      ) : null}
      <MaterialCommunityIcons name="chevron-right" size={22} color={colors.textMuted} />
    </Pressable>
  );
}

export default function SettingsScreen() {
  const { logout } = useAuth();
  const backend = useBackendStatus();

  // Preferences are UI-only for now (not persisted, theme is not applied yet).
  const [pushEnabled, setPushEnabled] = useState(true);
  const [emailEnabled, setEmailEnabled] = useState(false);
  const [overdueEnabled, setOverdueEnabled] = useState(true);
  const [theme, setTheme] = useState('Light');

  const confirmLogout = () => {
    Alert.alert('Log out', 'Are you sure you want to log out?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Log out', style: 'destructive', onPress: () => logout() },
    ]);
  };

  return (
    <ScreenContainer>
      <SectionHeader title="Notifications" style={styles.firstSection} />
      <AppCard padded={false}>
        <SwitchRow
          label="Push notifications"
          description="Issue assignments and approvals"
          value={pushEnabled}
          onValueChange={setPushEnabled}
        />
        <SwitchRow
          label="Email notifications"
          description="Daily summary of open issues"
          value={emailEnabled}
          onValueChange={setEmailEnabled}
        />
        <SwitchRow
          label="Overdue alerts"
          description="Corrective actions past due date"
          value={overdueEnabled}
          onValueChange={setOverdueEnabled}
          last
        />
      </AppCard>

      <SectionHeader title="Language" />
      <AppCard padded={false}>
        <LinkRow
          label="App language"
          value="English"
          onPress={() => showComingSoon('Additional languages', null)}
          last
        />
      </AppCard>

      <SectionHeader title="Theme" />
      <AppCard>
        <View style={styles.segmented}>
          {THEMES.map((option) => {
            const active = option === theme;
            return (
              <Pressable
                key={option}
                onPress={() => setTheme(option)}
                accessibilityRole="button"
                accessibilityState={{ selected: active }}
                style={[styles.segment, active && styles.segmentActive]}
              >
                <AppText
                  variant="bodyStrong"
                  color={active ? colors.textOnPrimary : colors.textSecondary}
                >
                  {option}
                </AppText>
              </Pressable>
            );
          })}
        </View>
        <NoticeBanner
          message="Theme selection is a preview. Dark mode is applied in a later phase."
          style={styles.themeNote}
        />
      </AppCard>

      <SectionHeader title="Security" />
      <AppCard padded={false}>
        <LinkRow
          label="Change password"
          onPress={() => showComingSoon('Password management', null)}
        />
        <LinkRow
          label="Biometric sign-in"
          onPress={() => showComingSoon('Biometric sign-in', null)}
          last
        />
      </AppCard>

      <SectionHeader title="About" />
      <AppCard>
        <InfoRow label="App" value={config.appName} />
        <InfoRow label="Version" value={config.appVersion} />
        <InfoRow label="Release" value="Phase 2 — Authentication & Core Management" />
        <InfoRow label="API URL" value={backend.kind === 'none' ? '—' : backend.baseUrl} last />
      </AppCard>
      <BackendStatus monitor={backend} style={styles.backend} />

      <AppButton
        title="Logout"
        icon="logout"
        variant="dangerOutline"
        onPress={confirmLogout}
        style={styles.logout}
      />
    </ScreenContainer>
  );
}

const styles = StyleSheet.create({
  firstSection: { marginTop: 0 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    padding: spacing.md,
    minHeight: 56,
  },
  divider: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  rowText: { flex: 1 },
  segmented: {
    flexDirection: 'row',
    backgroundColor: colors.neutralLight,
    borderRadius: radius.md,
    padding: 4,
  },
  segment: {
    flex: 1,
    minHeight: 40,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: radius.md - 2,
  },
  segmentActive: { backgroundColor: colors.primary },
  themeNote: { marginTop: spacing.md },
  backend: { marginTop: spacing.md },
  logout: { marginTop: spacing.xl },
});
