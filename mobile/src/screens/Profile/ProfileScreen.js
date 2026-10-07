import { MaterialCommunityIcons } from '@expo/vector-icons';
import { Alert, Pressable, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppCard from '../../components/AppCard';
import AppText from '../../components/AppText';
import IconBadge from '../../components/IconBadge';
import InfoRow from '../../components/InfoRow';
import ScreenContainer from '../../components/ScreenContainer';
import SectionHeader from '../../components/SectionHeader';
import { colors } from '../../constants/colors';
import { radius, spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { ROLES } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { formatDateTime, getInitials } from '../../utils/formatters';
import { canManageUsers } from '../../utils/permissions';

function MenuRow({ icon, label, onPress, last }) {
  return (
    <Pressable
      onPress={onPress}
      android_ripple={{ color: colors.primaryLight }}
      accessibilityRole="button"
      accessibilityLabel={label}
      style={[styles.menuRow, !last && styles.menuDivider]}
    >
      <IconBadge icon={icon} size={36} />
      <AppText variant="bodyStrong" style={styles.menuLabel}>
        {label}
      </AppText>
      <MaterialCommunityIcons name="chevron-right" size={22} color={colors.textMuted} />
    </Pressable>
  );
}

export default function ProfileScreen({ navigation }) {
  const { user, logout } = useAuth();
  if (!user) return null;

  const roleLabel = ROLES[user.role]?.label ?? user.role;
  const confirmLogout = () => {
    Alert.alert('Log out', 'Are you sure you want to log out?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Log out', style: 'destructive', onPress: () => logout() },
    ]);
  };

  return (
    <ScreenContainer hasTabBar>
      <View style={styles.identity}>
        <View style={styles.avatar}>
          <AppText variant="display" color={colors.textOnPrimary}>
            {getInitials(user.fullName)}
          </AppText>
        </View>
        <AppText variant="h1" style={styles.name}>
          {user.fullName}
        </AppText>
        <AppText variant="body" color={colors.textSecondary}>
          {roleLabel}
        </AppText>
      </View>

      <SectionHeader title="Account" style={styles.firstSection} />
      <AppCard>
        <InfoRow label="Name" value={user.fullName} />
        <InfoRow label="Role" value={roleLabel} />
        <InfoRow label="Email" value={user.email} />
        <InfoRow label="Phone" value={user.phone} />
        <InfoRow label="Company" value={user.companyName} />
        {user.supplierName ? <InfoRow label="Supplier" value={user.supplierName} /> : null}
        <InfoRow label="Last Login" value={formatDateTime(user.lastLogin)} last />
      </AppCard>

      <SectionHeader title="More" />
      <AppCard padded={false}>
        {canManageUsers(user) ? (
          <MenuRow
            icon="account-group-outline"
            label="User Management"
            onPress={() => navigation.navigate(ROUTES.USERS)}
          />
        ) : null}
        <MenuRow
          icon="bell-outline"
          label="Notifications"
          onPress={() => navigation.navigate(ROUTES.NOTIFICATIONS)}
        />
        <MenuRow
          icon="file-chart-outline"
          label="Reports"
          onPress={() => navigation.navigate(ROUTES.REPORTS)}
        />
        <MenuRow
          icon="robot-outline"
          label="AI Analysis"
          onPress={() => navigation.navigate(ROUTES.AI_ANALYSIS)}
        />
        <MenuRow
          icon="cog-outline"
          label="Settings"
          onPress={() => navigation.navigate(ROUTES.SETTINGS)}
          last
        />
      </AppCard>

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
  identity: { alignItems: 'center', paddingVertical: spacing.md },
  avatar: {
    width: 96,
    height: 96,
    borderRadius: radius.pill,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  logout: { marginTop: spacing.xl },
  name: { marginTop: spacing.md },
  firstSection: { marginTop: spacing.lg },
  menuRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.md },
  menuDivider: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border },
  menuLabel: { flex: 1 },
});
