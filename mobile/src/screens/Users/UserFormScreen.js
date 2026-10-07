import { useMemo, useState } from 'react';
import { Alert, StyleSheet } from 'react-native';

import AppButton from '../../components/AppButton';
import AppInput from '../../components/AppInput';
import ErrorView from '../../components/ErrorView';
import LoadingView from '../../components/LoadingView';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import SelectField from '../../components/SelectField';
import { spacing } from '../../constants/layout';
import { ROLES, toOptions } from '../../constants/status';
import { useAuth } from '../../context/AuthContext';
import { useAsync } from '../../hooks/useAsync';
import { useFormState } from '../../hooks/useFormState';
import {
  createUser,
  getSuppliers,
  getUser,
  setUserActive,
  updateUser,
} from '../../services/dataService';
import { validateUser } from '../../utils/validators';

const ROLE_OPTIONS = toOptions(ROLES);

function initialValues(user) {
  return {
    fullName: user?.fullName ?? '',
    email: user?.email ?? '',
    password: '',
    role: user?.role ?? 'QUALITY_ENGINEER',
    supplierId: user?.supplierId ?? null,
    companyName: user?.companyName ?? '',
    phone: user?.phone ?? '',
  };
}

function buildPayload(values, isEdit) {
  const isSupplierUser = values.role === 'SUPPLIER_USER';
  const blank = isEdit ? null : undefined;
  const payload = {
    fullName: values.fullName.trim(),
    email: values.email.trim(),
    role: values.role,
    companyName: values.companyName.trim() || blank,
    phone: values.phone.trim() || blank,
    supplierId: isSupplierUser ? values.supplierId : blank,
  };
  if (values.password) payload.password = values.password; // blank on edit keeps the old one
  return payload;
}

function UserForm({ navigation, user, onChanged }) {
  const { user: me } = useAuth();
  const isEdit = Boolean(user);
  const isSelf = isEdit && user.id === me?.id;
  const { values, errors, setErrors, setField } = useFormState(initialValues(user));
  const [saving, setSaving] = useState(false);
  const [togglingActive, setTogglingActive] = useState(false);
  const [submitError, setSubmitError] = useState('');

  const suppliers = useAsync(() => getSuppliers(), 'all-suppliers');
  const supplierOptions = useMemo(
    () =>
      (suppliers.data ?? []).map((supplier) => ({
        value: supplier.id,
        label: supplier.name,
        description: supplier.supplierCode,
      })),
    [suppliers.data],
  );

  const submit = async () => {
    const validation = validateUser(values, { isEdit });
    setErrors(validation);
    setSubmitError('');
    if (Object.keys(validation).length > 0) return;

    setSaving(true);
    try {
      const payload = buildPayload(values, isEdit);
      if (isEdit) await updateUser(user.id, payload);
      else await createUser(payload);
      navigation.goBack();
    } catch (error) {
      setErrors(error.fieldErrors ?? {});
      setSubmitError(error.message);
      setSaving(false);
    }
  };

  const confirmActiveChange = () => {
    const next = !user.isActive;
    Alert.alert(
      next ? 'Activate user' : 'Deactivate user',
      next
        ? `Allow ${user.fullName} to sign in again?`
        : `${user.fullName} will no longer be able to sign in. Their data is kept.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: next ? 'Activate' : 'Deactivate',
          style: next ? 'default' : 'destructive',
          onPress: async () => {
            setTogglingActive(true);
            setSubmitError('');
            try {
              await setUserActive(user.id, next);
              await onChanged();
            } catch (error) {
              setSubmitError(error.message);
            } finally {
              setTogglingActive(false);
            }
          },
        },
      ],
    );
  };

  return (
    <ScreenContainer keyboardAware>
      <AppInput
        label="Full Name *"
        value={values.fullName}
        onChangeText={setField('fullName')}
        error={errors.fullName}
        maxLength={120}
      />
      <AppInput
        label="Email *"
        value={values.email}
        onChangeText={setField('email')}
        error={errors.email}
        keyboardType="email-address"
        autoCapitalize="none"
        autoCorrect={false}
      />
      <AppInput
        label={isEdit ? 'New Password' : 'Password *'}
        value={values.password}
        onChangeText={setField('password')}
        error={errors.password}
        helper={
          isEdit
            ? 'Leave blank to keep the current password.'
            : 'At least 8 characters, with a letter and a number.'
        }
        secureTextEntry
        autoCapitalize="none"
        autoComplete="off"
      />
      <SelectField
        label="Role *"
        icon="shield-account-outline"
        value={values.role}
        options={ROLE_OPTIONS}
        onChange={setField('role')}
        error={errors.role}
        disabled={isSelf}
        helper={isSelf ? 'You cannot change your own role.' : undefined}
      />
      {values.role === 'SUPPLIER_USER' ? (
        <SelectField
          label="Supplier *"
          icon="factory"
          value={values.supplierId}
          options={supplierOptions}
          onChange={setField('supplierId')}
          error={errors.supplierId ?? suppliers.error?.message}
          placeholder={suppliers.loading ? 'Loading suppliers…' : 'Select a supplier'}
          disabled={suppliers.loading}
          helper="Supplier users only ever see this supplier's data."
        />
      ) : null}
      <AppInput
        label="Company Name"
        value={values.companyName}
        onChangeText={setField('companyName')}
        error={errors.companyName}
        maxLength={160}
      />
      <AppInput
        label="Phone"
        value={values.phone}
        onChangeText={setField('phone')}
        error={errors.phone}
        keyboardType="phone-pad"
        maxLength={40}
      />

      {submitError ? (
        <NoticeBanner
          tone="error"
          icon="alert-circle-outline"
          message={submitError}
          style={styles.banner}
        />
      ) : null}
      <AppButton
        title={isEdit ? 'Save Changes' : 'Create User'}
        onPress={submit}
        loading={saving}
      />
      {isEdit && !isSelf ? (
        <AppButton
          title={user.isActive ? 'Deactivate User' : 'Activate User'}
          icon={user.isActive ? 'account-cancel-outline' : 'account-check-outline'}
          variant={user.isActive ? 'dangerOutline' : 'secondary'}
          loading={togglingActive}
          onPress={confirmActiveChange}
          style={styles.secondary}
        />
      ) : null}
      <AppButton
        title="Cancel"
        variant="ghost"
        onPress={() => navigation.goBack()}
        disabled={saving}
        style={styles.secondary}
      />
    </ScreenContainer>
  );
}

export default function UserFormScreen({ navigation, route }) {
  const userId = route.params?.userId;
  const user = useAsync(() => (userId ? getUser(userId) : Promise.resolve(null)), userId ?? 'new');

  if (user.loading && !user.data && userId) return <LoadingView message="Loading user…" />;
  if (user.error && userId) return <ErrorView error={user.error} onRetry={user.reload} />;
  return (
    <UserForm
      navigation={navigation}
      user={user.data}
      onChanged={() => user.reload({ silent: true })}
    />
  );
}

const styles = StyleSheet.create({
  banner: { marginBottom: spacing.lg },
  secondary: { marginTop: spacing.sm },
});
