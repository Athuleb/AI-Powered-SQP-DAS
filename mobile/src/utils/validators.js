const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function isValidEmail(value) {
  return EMAIL_PATTERN.test(String(value).trim());
}

/** Returns an error message, or an empty string when the credentials are valid. */
export function validateLogin({ email, password }) {
  const errors = {};
  if (!email.trim()) errors.email = 'Email is required.';
  else if (!isValidEmail(email)) errors.email = 'Enter a valid email address.';
  if (!password) errors.password = 'Password is required.';
  return errors;
}

// --- shared helpers -------------------------------------------------------------------

const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const WHOLE_NUMBER_PATTERN = /^\d+$/;

/** True for a real calendar date written as YYYY-MM-DD. */
export function isValidIsoDate(value) {
  if (!DATE_PATTERN.test(value)) return false;
  const [year, month, day] = value.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day;
}

/** Today as YYYY-MM-DD in the device's local time zone. */
export function todayIsoDate() {
  const now = new Date();
  const pad = (value) => String(value).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

const isBlank = (value) => !String(value ?? '').trim();

// --- forms ----------------------------------------------------------------------------
// Each validator returns `{ field: message }`; an empty object means valid. The
// backend validates everything again and its messages are shown if it disagrees.

export function validateSupplier(values) {
  const errors = {};
  if (isBlank(values.name)) errors.name = 'Supplier name is required.';
  if (!isBlank(values.email) && !isValidEmail(values.email)) {
    errors.email = 'Enter a valid email address.';
  }
  if (!isBlank(values.qualityRating)) {
    const rating = String(values.qualityRating).trim();
    if (!WHOLE_NUMBER_PATTERN.test(rating) || Number(rating) > 100) {
      errors.qualityRating = 'Enter a whole number from 0 to 100.';
    }
  }
  return errors;
}

export function validateIssue(values, { isEdit }) {
  const errors = {};
  if (!isEdit && !values.supplierId) errors.supplierId = 'Select a supplier.';
  if (isBlank(values.title)) errors.title = 'Title is required.';
  if (isBlank(values.description)) errors.description = 'Description is required.';
  if (isBlank(values.partNumber)) errors.partNumber = 'Part number is required.';
  if (isBlank(values.partName)) errors.partName = 'Part name is required.';
  if (isBlank(values.defectType)) errors.defectType = 'Defect type is required.';

  ['quantityInspected', 'quantityAffected'].forEach((field) => {
    if (!isBlank(values[field]) && !WHOLE_NUMBER_PATTERN.test(String(values[field]).trim())) {
      errors[field] = 'Enter a whole number.';
    }
  });
  if (
    !errors.quantityAffected &&
    !errors.quantityInspected &&
    !isBlank(values.quantityAffected) &&
    !isBlank(values.quantityInspected) &&
    Number(values.quantityAffected) > Number(values.quantityInspected)
  ) {
    errors.quantityAffected = 'Cannot exceed the quantity inspected.';
  }

  if (isBlank(values.reportedDate)) errors.reportedDate = 'Reported date is required.';
  else if (!isValidIsoDate(values.reportedDate.trim())) {
    errors.reportedDate = 'Use the format YYYY-MM-DD.';
  }
  if (!isBlank(values.dueDate)) {
    if (!isValidIsoDate(values.dueDate.trim())) errors.dueDate = 'Use the format YYYY-MM-DD.';
    else if (!errors.reportedDate && values.dueDate.trim() < values.reportedDate.trim()) {
      errors.dueDate = 'Due date cannot be before the reported date.';
    }
  }
  return errors;
}

export function validateUser(values, { isEdit }) {
  const errors = {};
  if (isBlank(values.fullName)) errors.fullName = 'Full name is required.';
  if (isBlank(values.email)) errors.email = 'Email is required.';
  else if (!isValidEmail(values.email)) errors.email = 'Enter a valid email address.';

  if (!isEdit && !values.password) errors.password = 'Password is required.';
  if (values.password) {
    if (values.password.length < 8) errors.password = 'Use at least 8 characters.';
    else if (!/[A-Za-z]/.test(values.password) || !/\d/.test(values.password)) {
      errors.password = 'Include at least one letter and one number.';
    }
  }
  if (!values.role) errors.role = 'Select a role.';
  if (values.role === 'SUPPLIER_USER' && !values.supplierId) {
    errors.supplierId = 'Supplier users must be linked to a supplier.';
  }
  return errors;
}

export function validateRegistration(values) {
  const errors = {};
  if (isBlank(values.fullName)) errors.fullName = 'Full name is required.';
  if (isBlank(values.email)) errors.email = 'Email is required.';
  else if (!isValidEmail(values.email)) errors.email = 'Enter a valid email address.';

  if (!values.password) errors.password = 'Password is required.';
  else if (values.password.length < 8) errors.password = 'Use at least 8 characters.';
  else if (!/[A-Za-z]/.test(values.password) || !/\d/.test(values.password)) {
    errors.password = 'Include at least one letter and one number.';
  }

  if (!values.confirmPassword) errors.confirmPassword = 'Confirm your password.';
  else if (values.password && values.confirmPassword !== values.password) {
    errors.confirmPassword = 'Passwords do not match.';
  }

  if (!values.role) errors.role = 'Select a user type.';
  if (values.role === 'SUPPLIER_USER' && !values.supplierId) {
    errors.supplierId = 'Select the supplier this account belongs to.';
  }
  if (isBlank(values.verificationCode)) {
    errors.verificationCode = 'Prototype verification code is required.';
  }
  return errors;
}
