import { MaterialCommunityIcons } from '@expo/vector-icons';
import { KeyboardAvoidingView, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { colors } from '../constants/colors';
import { radius, sizes, spacing } from '../constants/layout';
import AppText from './AppText';

/** Shared Login / Registration frame: title, subtitle, and a scrollable sheet. */
export default function AuthScaffold({ children }) {
  const insets = useSafeAreaInsets();

  return (
    <KeyboardAvoidingView style={styles.root} behavior="padding">
      <ScrollView
        contentContainerStyle={styles.scroll}
        keyboardShouldPersistTaps="handled"
        automaticallyAdjustKeyboardInsets
        showsVerticalScrollIndicator={false}
      >
        <View style={[styles.hero, { paddingTop: insets.top + spacing.xxl }]}>
          <View style={styles.logo}>
            <MaterialCommunityIcons name="shield-check" size={36} color={colors.primary} />
          </View>
          <AppText variant="h1" color={colors.textOnPrimary} style={styles.title}>
            SQP-DAS
          </AppText>
          <AppText variant="body" color={colors.textOnPrimaryMuted} style={styles.subtitle}>
            Supplier Quality Response and Document Automation System
          </AppText>
        </View>

        <View style={[styles.sheet, { paddingBottom: insets.bottom + spacing.xl }]}>{children}</View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

export const authFormStyle = { width: '100%', maxWidth: sizes.maxContentWidth, alignSelf: 'center' };

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.primary },
  scroll: { flexGrow: 1 },
  hero: {
    alignItems: 'center',
    paddingBottom: spacing.xxl + spacing.lg,
    paddingHorizontal: spacing.xl,
  },
  logo: {
    width: 68,
    height: 68,
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.lg,
  },
  title: { textAlign: 'center' },
  subtitle: { textAlign: 'center', marginTop: spacing.xs },
  sheet: {
    flexGrow: 1,
    backgroundColor: colors.surface,
    borderTopLeftRadius: radius.lg + 6,
    borderTopRightRadius: radius.lg + 6,
    paddingTop: spacing.xl,
    paddingHorizontal: spacing.xl,
  },
});
