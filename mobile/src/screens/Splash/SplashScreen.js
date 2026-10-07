import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import AppText from '../../components/AppText';
import { colors } from '../../constants/colors';
import { config } from '../../constants/config';
import { radius, spacing } from '../../constants/layout';

export default function SplashScreen() {
  const insets = useSafeAreaInsets();

  return (
    <View
      style={[
        styles.container,
        { paddingTop: insets.top, paddingBottom: insets.bottom + spacing.lg },
      ]}
    >
      <View style={styles.center}>
        {/* Logo placeholder: swap for the brand mark in src/assets when available. */}
        <View style={styles.logo}>
          <MaterialCommunityIcons name="shield-check" size={56} color={colors.primary} />
        </View>
        <AppText variant="display" color={colors.textOnPrimary} style={styles.title}>
          AI-Powered Supplier Quality
        </AppText>
        <AppText variant="h3" color={colors.textOnPrimaryMuted} style={styles.subtitle}>
          Response & Document Automation
        </AppText>
      </View>
      <AppText variant="caption" color={colors.textOnPrimaryMuted}>
        Version {config.appVersion}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.primary,
    alignItems: 'center',
    paddingHorizontal: spacing.xl,
  },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  logo: {
    width: 104,
    height: 104,
    borderRadius: radius.lg + 8,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.xl,
  },
  title: { textAlign: 'center' },
  subtitle: { textAlign: 'center', marginTop: spacing.sm, fontWeight: '500' },
});
