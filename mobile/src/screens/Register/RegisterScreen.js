import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, View } from 'react-native';

import AppButton from '../../components/AppButton';
import AppInput from '../../components/AppInput';
import AppText from '../../components/AppText';
import AuthScaffold, { authFormStyle } from '../../components/AuthScaffold';
import ErrorView from '../../components/ErrorView';
import NoticeBanner from '../../components/NoticeBanner';
import SelectField from '../../components/SelectField';
import { colors } from '../../constants/colors';
import { spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { ROLES } from '../../constants/status';
import { useAsync } from '../../hooks/useAsync';
import { useFormState } from '../../hooks/useFormState';
import { ERROR_TYPES } from '../../services/api';
import { fetchRegistrationOptions, register } from '../../services/authService';
import { validateRegistration } from '../../utils/validators';

const PROTOTYPE_NOTICE = 'Prototype verification only — no email or SMS is sent.';

const ROLE_DESCRIPTIONS = {
  QUALITY_ENGINEER: 'Create issues, upload documents, and prepare drafts.',
  QUALITY_MANAGER: 'Review quality performance and corrective actions.',
  SUPPLIER_USER: 'Respond to issues for one supplier.',
};

const FIELD_NAMES = {
  full_name: 'fullName',
  fullName: 'fullName',
  confirm_password: 'confirmPassword',
  confirmPassword: 'confirmPassword',
  verification_code: 'verificationCode',
  verificationCode: 'verificationCode',
  supplier_id: 'supplierId',
  supplierId: 'supplierId',
  email: 'email',
  password: 'password',
  role: 'role',
};

function fieldErrorsFrom(error) {
  const mapped = {};
  Object.entries(error.fieldErrors ?? {}).forEach(([field, message]) => {
    mapped[FIELD_NAMES[field] ?? field] = message;
  });
  return mapped;
}

export default function RegisterScreen({ navigation }) {
  const options = useAsync(fetchRegistrationOptions, 'registration-options');
  const { values, errors, setErrors, setField } = useFormState({
    fullName: '',
    email: '',
    password: '',
    confirmPassword: '',
    role: 'QUALITY_ENGINEER',
    supplierId: null,
    verificationCode: '',
  });
  const [submitError, setSubmitError] = useState('');
  const [loading, setLoading] = useState(false);

  const roles = useMemo(
    () => (options.data?.roles ?? []).filter((role) => role !== 'ADMIN'),
    [options.data],
  );
  const roleOptions = useMemo(
    () =>
      roles.map((role) => ({
        value: role,
        label: ROLES[role]?.label ?? role,
        description: ROLE_DESCRIPTIONS[role],
      })),
    [roles],
  );
  const supplierOptions = useMemo(
    () =>
      (options.data?.suppliers ?? []).map((supplier) => ({
        value: supplier.id,
        label: supplier.name,
        description: supplier.supplierCode,
      })),
    [options.data],
  );

  useEffect(() => {
    if (roles.length && !roles.includes(values.role)) {
      setField('role')(roles[0]);
    }
  }, [roles, setField, values.role]);

  const registrationClosed = options.data?.registrationEnabled === false;

  const handleRegister = async () => {
    const validation = validateRegistration(values);
    setErrors(validation);
    setSubmitError('');
    if (Object.keys(validation).length > 0 || loading || registrationClosed) return;

    setLoading(true);
    try {
      const payload = {
        fullName: values.fullName.trim(),
        email: values.email.trim(),
        password: values.password,
        confirmPassword: values.confirmPassword,
        role: values.role,
        verificationCode: values.verificationCode.trim(),
      };
      if (values.role === 'SUPPLIER_USER') payload.supplierId = values.supplierId;
      await register(payload);
      setField('password')('');
      setField('confirmPassword')('');
      setField('verificationCode')('');
      navigation.navigate(ROUTES.LOGIN, { registered: true });
    } catch (error) {
      const fieldErrors = fieldErrorsFrom(error);
      if (error.type === ERROR_TYPES.CONFLICT) {
        fieldErrors.email = error.message;
      }
      if (Object.keys(fieldErrors).length > 0) setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length || error.type === ERROR_TYPES.CONFLICT) {
        setSubmitError(error.message || 'Unable to create the account. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthScaffold>
      <View style={authFormStyle}>
        <AppText variant="h2" style={styles.heading}>
          Create an account
        </AppText>

        <NoticeBanner
          tone="info"
          icon="shield-check-outline"
          message={options.data?.notice || PROTOTYPE_NOTICE}
          style={styles.notice}
        />

        {options.loading ? (
          <ActivityIndicator color={colors.primary} style={styles.spinner} />
        ) : null}
        {options.error ? (
          <ErrorView error={options.error} onRetry={() => options.reload()} style={styles.error} />
        ) : null}

        {options.data ? (
          <>
            {registrationClosed ? (
              <NoticeBanner
                tone="warning"
                message="Public registration is turned off. Ask an administrator for an account."
                style={styles.notice}
              />
            ) : null}
            {options.data.managerRequiresApproval ? (
              <NoticeBanner
                tone="info"
                message="Quality Manager accounts require administrator approval."
                style={styles.notice}
              />
            ) : null}

            <AppInput
              label="Full name"
              icon="account-outline"
              value={values.fullName}
              onChangeText={setField('fullName')}
              error={errors.fullName}
              placeholder="Your name"
              autoCapitalize="words"
              autoComplete="name"
              textContentType="name"
            />
            <AppInput
              label="Email address"
              icon="email-outline"
              value={values.email}
              onChangeText={setField('email')}
              error={errors.email}
              placeholder="name@company.com"
              keyboardType="email-address"
              autoCapitalize="none"
              autoComplete="email"
              autoCorrect={false}
              textContentType="username"
            />
            <AppInput
              label="Password"
              icon="lock-outline"
              value={values.password}
              onChangeText={setField('password')}
              error={errors.password}
              placeholder="At least 8 characters"
              secureTextEntry
              autoCapitalize="none"
              autoComplete="password-new"
              textContentType="newPassword"
            />
            <AppInput
              label="Confirm password"
              icon="lock-check-outline"
              value={values.confirmPassword}
              onChangeText={setField('confirmPassword')}
              error={errors.confirmPassword}
              placeholder="Repeat your password"
              secureTextEntry
              autoCapitalize="none"
              autoComplete="password-new"
              textContentType="newPassword"
            />
            <SelectField
              label="User type"
              icon="account-tie-outline"
              value={values.role}
              options={roleOptions}
              onChange={(role) => {
                setField('role')(role);
                if (role !== 'SUPPLIER_USER') setField('supplierId')(null);
              }}
              error={errors.role}
              placeholder="Select a user type"
            />
            {values.role === 'SUPPLIER_USER' ? (
              <SelectField
                label="Supplier"
                icon="factory"
                value={values.supplierId}
                options={supplierOptions}
                onChange={setField('supplierId')}
                error={errors.supplierId}
                placeholder={
                  supplierOptions.length ? 'Select your supplier' : 'No suppliers are available'
                }
                helper="This account can see only this supplier's records."
              />
            ) : null}
            <AppInput
              label="Prototype Verification Code"
              icon="key-outline"
              value={values.verificationCode}
              onChangeText={setField('verificationCode')}
              error={errors.verificationCode}
              placeholder="Enter the prototype code"
              keyboardType="number-pad"
              autoCapitalize="none"
              autoCorrect={false}
              maxLength={32}
            />

            {submitError ? (
              <NoticeBanner
                tone="error"
                icon="alert-circle-outline"
                message={submitError}
                style={styles.notice}
              />
            ) : null}

            <AppButton
              title="Register"
              onPress={handleRegister}
              loading={loading}
              disabled={loading || registrationClosed}
            />
          </>
        ) : null}

        <Pressable
          onPress={() => navigation.navigate(ROUTES.LOGIN)}
          hitSlop={8}
          accessibilityRole="button"
          accessibilityLabel="Back to sign in"
          style={styles.link}
        >
          <AppText variant="bodyStrong" color={colors.primary}>
            Already have an account? Sign in
          </AppText>
        </Pressable>
      </View>
    </AuthScaffold>
  );
}

const styles = StyleSheet.create({
  heading: { marginBottom: spacing.lg },
  notice: { marginBottom: spacing.lg },
  spinner: { marginVertical: spacing.lg },
  error: { flex: 0, paddingVertical: spacing.lg },
  link: { alignSelf: 'center', marginTop: spacing.lg, paddingVertical: spacing.xs },
});
