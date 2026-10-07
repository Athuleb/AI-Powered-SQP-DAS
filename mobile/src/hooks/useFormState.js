import { useCallback, useState } from 'react';

/** Field values and per-field errors for a form; editing a field clears its error. */
export function useFormState(initialValues) {
  const [values, setValues] = useState(initialValues);
  const [errors, setErrors] = useState({});

  const setField = useCallback(
    (field) => (value) => {
      setValues((current) => ({ ...current, [field]: value }));
      setErrors((current) => (current[field] ? { ...current, [field]: undefined } : current));
    },
    [],
  );

  return { values, errors, setErrors, setField };
}
