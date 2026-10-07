import { useState } from 'react';
import { StyleSheet } from 'react-native';

import AppButton from '../../components/AppButton';
import AppInput from '../../components/AppInput';
import ErrorView from '../../components/ErrorView';
import LoadingView from '../../components/LoadingView';
import NoticeBanner from '../../components/NoticeBanner';
import ScreenContainer from '../../components/ScreenContainer';
import { spacing } from '../../constants/layout';
import { ROUTES } from '../../constants/routes';
import { useAsync } from '../../hooks/useAsync';
import { useFormState } from '../../hooks/useFormState';
import { createSupplier, getSupplier, updateSupplier } from '../../services/dataService';
import { validateSupplier } from '../../utils/validators';

const TEXT_FIELDS = [
  'companyName',
  'contactPerson',
  'email',
  'phone',
  'address',
  'city',
  'state',
  'country',
];

function initialValues(supplier) {
  const values = {
    supplierCode: supplier?.supplierCode ?? '',
    name: supplier?.name ?? '',
    qualityRating:
      supplier?.qualityRating === null || !supplier ? '' : String(supplier.qualityRating),
  };
  TEXT_FIELDS.forEach((field) => {
    values[field] = supplier?.[field] ?? '';
  });
  return values;
}

/** Creating omits blank optional fields; editing sends `null` for a cleared one. */
function buildPayload(values, isEdit) {
  const payload = { name: values.name.trim() };
  const optional = (value) => {
    const trimmed = String(value).trim();
    return trimmed || (isEdit ? null : undefined);
  };
  TEXT_FIELDS.forEach((field) => {
    payload[field] = optional(values[field]);
  });
  const rating = String(values.qualityRating).trim();
  payload.qualityRating = rating ? Number(rating) : isEdit ? null : undefined;
  const code = values.supplierCode.trim();
  if (code) payload.supplierCode = code;
  return payload;
}

function SupplierForm({ navigation, supplier }) {
  const isEdit = Boolean(supplier);
  const { values, errors, setErrors, setField } = useFormState(initialValues(supplier));
  const [saving, setSaving] = useState(false);
  const [submitError, setSubmitError] = useState('');

  const submit = async () => {
    const validation = validateSupplier(values);
    setErrors(validation);
    setSubmitError('');
    if (Object.keys(validation).length > 0) return;

    setSaving(true);
    try {
      const payload = buildPayload(values, isEdit);
      if (isEdit) {
        await updateSupplier(supplier.id, payload);
        navigation.goBack();
      } else {
        const created = await createSupplier(payload);
        navigation.replace(ROUTES.SUPPLIER_DETAILS, { supplierId: created.id });
      }
    } catch (error) {
      setErrors(error.fieldErrors ?? {});
      setSubmitError(error.message);
      setSaving(false);
    }
  };

  return (
    <ScreenContainer keyboardAware>
      <AppInput
        label="Supplier Name *"
        value={values.name}
        onChangeText={setField('name')}
        error={errors.name}
        placeholder="e.g. ABC Manufacturing"
        maxLength={160}
      />
      <AppInput
        label="Supplier Code"
        value={values.supplierCode}
        onChangeText={setField('supplierCode')}
        error={errors.supplierCode}
        helper={isEdit ? undefined : 'Leave blank to generate one automatically (SUP-009 style).'}
        autoCapitalize="characters"
        maxLength={20}
      />
      <AppInput
        label="Company Name"
        value={values.companyName}
        onChangeText={setField('companyName')}
        error={errors.companyName}
        maxLength={200}
      />
      <AppInput
        label="Contact Person"
        value={values.contactPerson}
        onChangeText={setField('contactPerson')}
        error={errors.contactPerson}
        maxLength={120}
      />
      <AppInput
        label="Email"
        value={values.email}
        onChangeText={setField('email')}
        error={errors.email}
        keyboardType="email-address"
        autoCapitalize="none"
        autoCorrect={false}
      />
      <AppInput
        label="Phone"
        value={values.phone}
        onChangeText={setField('phone')}
        error={errors.phone}
        keyboardType="phone-pad"
        maxLength={40}
      />
      <AppInput
        label="Address"
        value={values.address}
        onChangeText={setField('address')}
        error={errors.address}
        maxLength={255}
      />
      <AppInput
        label="City"
        value={values.city}
        onChangeText={setField('city')}
        error={errors.city}
        maxLength={100}
      />
      <AppInput
        label="State"
        value={values.state}
        onChangeText={setField('state')}
        error={errors.state}
        maxLength={100}
      />
      <AppInput
        label="Country"
        value={values.country}
        onChangeText={setField('country')}
        error={errors.country}
        maxLength={100}
      />
      <AppInput
        label="Quality Rating (0-100)"
        value={values.qualityRating}
        onChangeText={setField('qualityRating')}
        error={errors.qualityRating}
        keyboardType="number-pad"
        helper="Leave blank if the supplier has not been rated yet."
        maxLength={3}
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
        title={isEdit ? 'Save Changes' : 'Create Supplier'}
        onPress={submit}
        loading={saving}
      />
      <AppButton
        title="Cancel"
        variant="ghost"
        onPress={() => navigation.goBack()}
        disabled={saving}
        style={styles.cancel}
      />
    </ScreenContainer>
  );
}

export default function SupplierFormScreen({ navigation, route }) {
  const supplierId = route.params?.supplierId;
  const supplier = useAsync(
    () => (supplierId ? getSupplier(supplierId) : Promise.resolve(null)),
    supplierId ?? 'new',
  );

  if (supplier.loading && !supplier.data && supplierId) {
    return <LoadingView message="Loading supplier…" />;
  }
  if (supplier.error && supplierId) {
    return <ErrorView error={supplier.error} onRetry={supplier.reload} />;
  }
  return <SupplierForm navigation={navigation} supplier={supplier.data} />;
}

const styles = StyleSheet.create({
  banner: { marginBottom: spacing.lg },
  cancel: { marginTop: spacing.sm },
});
