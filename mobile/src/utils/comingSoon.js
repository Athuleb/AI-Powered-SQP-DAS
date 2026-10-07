import { Alert } from 'react-native';

/**
 * Standard "not implemented yet" response for features that do not exist yet.
 * Nothing is faked: the user is told plainly that it is unavailable, and
 * which phase delivers it when that is known (`phase` may be null).
 */
export function showComingSoon(feature, phase, message) {
  if (phase) {
    Alert.alert(
      `Coming in Phase ${phase}`,
      message ?? `${feature} will be available in Phase ${phase}.`,
    );
    return;
  }
  Alert.alert('Not available yet', message ?? `${feature} is not available yet.`);
}
