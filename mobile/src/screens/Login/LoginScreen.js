import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useRef, useState } from 'react';
import { KeyboardAvoidingView, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import AppButton from '../../components/AppButton';
import AppInput from '../../components/AppInput';
import AppText from '../../components/AppText';
import BackendStatus from '../../components/BackendStatus';
import NoticeBanner from '../../components/NoticeBanner';
import { colors } from '../../constants/colors';
import { radius, sizes, spacing } from '../../constants/layout';
import { useAuth } from '../../context/AuthContext';
import { useBackendStatus } from '../../hooks/useBackendStatus';
import { showComingSoon } from '../../utils/comingSoon';
import { validateLogin } from '../../utils/validators';

export default function LoginScreen() {
  const insets = useSafeAreaInsets();
  const { login, sessionNotice } = useAuth();
  const backend = useBackendStatus();
  const passwordRef = useRef(null);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    const validation = validateLogin({ email, password });
    setErrors(validation);
    setSubmitError('');
    if (Object.keys(validation).length > 0) return;

    setLoading(true);
    try {
      await login({ email: email.trim(), password });
      // On success the navigator swaps to the main app, which unmounts this screen.
    } catch (error) {
      setSubmitError(error.message || 'Unable to sign in. Please try again.');
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView style={styles.root} behavior="padding">
      <ScrollView
        contentContainerStyle={styles.scroll}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <View style={[styles.hero, { paddingTop: insets.top + spacing.xxl }]}>
          <View style={styles.logo}>
            <MaterialCommunityIcons name="shield-check" size={36} color={colors.primary} />
          </View>
          <AppText variant="h1" color={colors.textOnPrimary} style={styles.title}>
            AI-Powered Supplier Quality
          </AppText>
          <AppText variant="body" color={colors.textOnPrimaryMuted} style={styles.subtitle}>
            Response & Document Automation
          </AppText>
        </View>

        <View style={[styles.sheet, { paddingBottom: insets.bottom + spacing.xl }]}>
          <View style={styles.form}>
            <AppText variant="h2" style={styles.heading}>
              Sign in
            </AppText>

            <AppInput
              label="Email"
              icon="email-outline"
              value={email}
              onChangeText={setEmail}
              error={errors.email}
              placeholder="name@company.com"
              keyboardType="email-address"
              autoCapitalize="none"
              autoComplete="email"
              autoCorrect={false}
              returnKeyType="next"
              onSubmitEditing={() => passwordRef.current?.focus()}
              blurOnSubmit={false}
            />
            <AppInput
              label="Password"
              icon="lock-outline"
              value={password}
              onChangeText={setPassword}
              error={errors.password}
              placeholder="Enter your password"
              secureTextEntry
              autoCapitalize="none"
              autoComplete="password"
              returnKeyType="done"
              inputRef={passwordRef}
              onSubmitEditing={handleLogin}
            />

            {sessionNotice && !submitError ? (
              <NoticeBanner
                tone="warning"
                icon="information-outline"
                message={sessionNotice}
                style={styles.submitError}
              />
            ) : null}
            {submitError ? (
              <NoticeBanner
                tone="error"
                icon="alert-circle-outline"
                message={submitError}
                style={styles.submitError}
              />
            ) : null}

            <AppButton title="Login" onPress={handleLogin} loading={loading} />

            <Pressable
              onPress={() =>
                showComingSoon(
                  'Password reset',
                  null,
                  'Please contact your administrator to reset your password.',
                )
              }
              hitSlop={8}
              accessibilityRole="button"
              style={styles.forgot}
            >
              <AppText variant="bodyStrong" color={colors.primary}>
                Forgot Password?
              </AppText>
            </Pressable>

            <AppText variant="caption" color={colors.textMuted} style={styles.accountHint}>
              Accounts are created by your administrator.
            </AppText>
          </View>

          <BackendStatus monitor={backend} variant="inline" style={styles.status} />
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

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
  form: { width: '100%', maxWidth: sizes.maxContentWidth, alignSelf: 'center' },
  heading: { marginBottom: spacing.lg },
  submitError: { marginBottom: spacing.lg },
  forgot: { alignSelf: 'center', marginTop: spacing.lg, paddingVertical: spacing.xs },
  accountHint: { textAlign: 'center', marginTop: spacing.md },
  status: { marginTop: spacing.lg },
});
