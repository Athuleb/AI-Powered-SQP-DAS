import { useRef, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppInput from '../../components/AppInput';
import AppText from '../../components/AppText';
import AuthScaffold, { authFormStyle } from '../../components/AuthScaffold';
import BackendStatus from '../../components/BackendStatus';
import NoticeBanner from '../../components/NoticeBanner';
import { colors } from '../../constants/colors';
import { spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { useAuth } from '../../context/AuthContext';
import { useBackendStatus } from '../../hooks/useBackendStatus';
import { showComingSoon } from '../../utils/comingSoon';
import { validateLogin } from '../../utils/validators';

export default function LoginScreen({ navigation, route }) {
  const { login, sessionNotice } = useAuth();
  const backend = useBackendStatus();
  const passwordRef = useRef(null);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState('');
  const [loading, setLoading] = useState(false);
  const justRegistered = Boolean(route.params?.registered);

  const handleLogin = async () => {
    const validation = validateLogin({ email, password });
    setErrors(validation);
    setSubmitError('');
    if (Object.keys(validation).length > 0) return;

    setLoading(true);
    if (justRegistered) navigation.setParams({ registered: undefined });
    try {
      await login({ email: email.trim(), password });
      setPassword('');
      // On success the navigator swaps to the main app, which unmounts this screen.
    } catch (error) {
      setSubmitError(error.message || 'Unable to sign in. Please try again.');
      setLoading(false);
    }
  };

  return (
    <AuthScaffold>
      <View style={authFormStyle}>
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
        textContentType="username"
        blurOnSubmit={false}
        onSubmitEditing={() => passwordRef.current?.focus()}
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
        textContentType="password"
        returnKeyType="done"
        inputRef={passwordRef}
        onSubmitEditing={handleLogin}
      />

      {justRegistered && !submitError ? (
        <NoticeBanner
          tone="success"
          icon="check-circle-outline"
          message="Account created. Sign in with the email and password you just chose."
          style={styles.submitError}
        />
      ) : null}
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

      <AppButton title="Login" onPress={handleLogin} loading={loading} disabled={loading} />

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
        style={styles.link}
      >
        <AppText variant="bodyStrong" color={colors.primary}>
          Forgot Password?
        </AppText>
      </Pressable>

      <Pressable
        onPress={() => navigation.navigate(ROUTES.REGISTER)}
        hitSlop={8}
        accessibilityRole="button"
        accessibilityLabel="Create an account"
        style={styles.link}
      >
        <AppText variant="bodyStrong" color={colors.primary}>
          Create an account
        </AppText>
      </Pressable>

      <BackendStatus monitor={backend} variant="inline" style={styles.status} />
      </View>
    </AuthScaffold>
  );
}

const styles = StyleSheet.create({
  heading: { marginBottom: spacing.lg },
  submitError: { marginBottom: spacing.lg },
  link: { alignSelf: 'center', marginTop: spacing.lg, paddingVertical: spacing.xs },
  status: { marginTop: spacing.lg },
});
