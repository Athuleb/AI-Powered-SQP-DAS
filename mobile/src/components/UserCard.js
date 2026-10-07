import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';

import { colors } from '../constants/colors';
import { radius, spacing } from '../constants/layout';
import { ROLES } from '../constants/status';
import { getInitials } from '../utils/formatters';
import AppCard from './AppCard';
import AppText from './AppText';
import StatusBadge from './StatusBadge';

export default function UserCard({ user, onPress }) {
  return (
    <AppCard
      onPress={onPress}
      accessibilityLabel={`${user.fullName}, ${ROLES[user.role]?.label ?? user.role}, ${
        user.isActive ? 'active' : 'inactive'
      }`}
    >
      <View style={styles.row}>
        <View style={[styles.avatar, !user.isActive && styles.avatarInactive]}>
          <AppText variant="bodyStrong" color={colors.textOnPrimary}>
            {getInitials(user.fullName)}
          </AppText>
        </View>
        <View style={styles.text}>
          <AppText variant="h3" numberOfLines={1}>
            {user.fullName}
          </AppText>
          <AppText variant="caption" color={colors.textSecondary} numberOfLines={1}>
            {user.email}
          </AppText>
          {user.supplierName || user.companyName ? (
            <View style={styles.company}>
              <MaterialCommunityIcons name="domain" size={14} color={colors.textMuted} />
              <AppText variant="caption" color={colors.textMuted} numberOfLines={1}>
                {user.supplierName ?? user.companyName}
              </AppText>
            </View>
          ) : null}
        </View>
      </View>
      <View style={styles.badges}>
        <StatusBadge type="role" value={user.role} />
        <StatusBadge type="userActive" value={String(user.isActive)} />
      </View>
    </AppCard>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  avatar: {
    width: 44,
    height: 44,
    borderRadius: radius.pill,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarInactive: { backgroundColor: colors.textMuted },
  text: { flex: 1, gap: 1 },
  company: { flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: 2 },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginTop: spacing.md },
});
