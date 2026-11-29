// SPDX-License-Identifier: AGPL-3.0-only
// Access actions must stay usable while unrelated discovery/list work is busy.
async function accessAction(button, fn) {
  if (button.disabled) return;
  button.disabled = true;
  button.setAttribute?.('aria-busy', 'true');
  try {
    await fn();
  } catch (error) {
    $('owner-plex-id-result').textContent = error.message;
  } finally {
    button.disabled = false;
    button.removeAttribute?.('aria-busy');
  }
}
async function loadOwnerAccess() {
  try {
    const response = await fetch('/api/auth/status', { cache: 'no-store' });
    const result = await response.json();
    if (!response.ok) throw Error('Access settings could not be checked.');
    $('owner-access-status').textContent = result.enabled
      ? result.plex_enabled
        ? 'Plex sign-in enabled. Active profile: ' + (result.profile?.name || 'Owner') + '.'
        : 'Owner password sign-in is enabled. This browser is signed in.'
      : 'Local access mode. Owner sign-in is not enabled.';
    $('owner-sign-out').hidden = !result.enabled || !result.authenticated;
    window.ownerAccessEnabled = result.enabled;
    await loadHouseholdSharing();
  } catch (error) {
    $('owner-access-status').textContent = error.message;
  }
}
const settingsBeforeOwnerAccess = loadWorkflowSettings;
loadWorkflowSettings = async function () {
  if (state.active_profile?.role !== 'member') await settingsBeforeOwnerAccess();
  await loadOwnerAccess();
};
$('owner-sign-out').onclick = (e) =>
  accessAction(e.target, async () => {
    await api('auth/logout', {});
    window.location.reload();
  });

$('owner-plex-id-find').onclick = (event) =>
  accessAction(event.target, async () => {
    $('owner-plex-id-result').textContent = 'Checking your connected Plex account...';
    $('owner-plex-enable').hidden = true;
    window.verifiedOwnerAccount = null;
    try {
      const result = await api('owner/plex-account', {});
      window.verifiedOwnerAccount = result;
      $('owner-plex-enable').hidden = Boolean(window.ownerAccessEnabled);
      $('owner-plex-id-result').textContent =
        'Verified ' +
        result.account +
        '. Next, choose Enable Plex household sign-in to select your Plex Home profile. Your existing owner data will be preserved.';
    } catch (error) {
      $('owner-plex-id-result').textContent = error.message;
    }
  });
$('profile-switch').onclick = () => window.location.assign('/profiles');
function applyHouseholdProfileUI() {
  const profile = state.active_profile,
    member = profile?.role === 'member';
  $('profile-switch').hidden = !profile || profile.user_id === 'owner';
  if (profile) $('profile-switch').textContent = profile.name || 'Switch profile';
  $('requests-nav').hidden = member;
  $('owner-plex-id-find').hidden = member;
  for (const tab of ['requests', 'notifications', 'backups'])
    $('settings-tab-' + tab).hidden = member;
  const downloads = document.querySelector('[data-lists-tab=downloads]');
  if (downloads) downloads.hidden = member;
  if (member) {
    for (const control of document.querySelectorAll('#settings-form input,#settings-form button'))
      control.disabled = true;
    $('plex-signin').hidden = true;
    $('plex-check-login').hidden = true;
    $('plex-test').hidden = true;
  }
}
const renderBeforeProfiles = render;
render = function () {
  renderBeforeProfiles();
  applyHouseholdProfileUI();
};

$('owner-plex-enable').onclick = (event) =>
  accessAction(event.target, async () => {
    const account = window.verifiedOwnerAccount;
    if (!account) return;
    if (
      !window.confirm(
        'Enable Plex household sign-in for ' +
          account.account +
          '? Existing lists stay in the owner workspace. Family profiles get separate personal state. This browser will then choose a Home profile.'
      )
    )
      return;
    try {
      await api('owner/plex-enable', { account_id: account.id });
      window.location.assign('/profiles');
    } catch (error) {
      $('owner-plex-id-result').textContent = error.message;
    }
  });

window.addEventListener('pageshow', (event) => {
  if (event.persisted) {
    document.documentElement.style.visibility = 'hidden';
    window.location.reload();
  }
});

// Owner policy shares playlist contents, never profile history or Companion state.
let householdStatusTimer = null;
function showHouseholdSharing(result) {
  clearTimeout(householdStatusTimer);
  if (result.running && !$('settings-access').hidden)
    householdStatusTimer = setTimeout(loadHouseholdSharing, 3000);
  $('household-sharing-owner').hidden = result.can_manage === false;
  $('household-sharing-enabled').checked = Boolean(result.enabled);
  $('household-sharing-sync').hidden = !result.enabled;
  $('household-sharing-status').textContent = result.running
    ? 'Sharing playlists in the background. You can keep using Listweavarr.'
    : result.enabled
      ? 'Household sharing is enabled.'
      : 'Household sharing is off.';
  const report = result.report || {};
  if (report.error) $('household-sharing-status').textContent = report.error;
  const profiles = result.can_manage === false && report.name ? [report] : report.profiles || [];
  $('household-sharing-results').innerHTML = profiles
    .map(
      (profile) =>
        '<p><strong>' +
        esc(profile.name) +
        '</strong> | ' +
        (profile.pending
          ? esc(profile.message)
          : `${profile.updated || 0} updated | ${profile.unchanged || 0} current | ${profile.unavailable || 0} unavailable` +
            (profile.errors?.length
              ? ' | ' +
                esc(profile.errors.map((error) => error.title + ': ' + error.message).join(' '))
              : '')) +
        '</p>'
    )
    .join('');
}
async function loadHouseholdSharing() {
  try {
    const response = await fetch('/api/household-playlists', { cache: 'no-store' });
    const result = await response.json();
    if (!response.ok) throw Error(result.error || 'Sharing status could not be checked.');
    showHouseholdSharing(result);
  } catch (error) {
    $('household-sharing-status').textContent = error.message;
  }
}
for (const [id, path] of [
  ['household-sharing-save', 'settings'],
  ['household-sharing-sync', 'sync'],
]) {
  $(id).onclick = (event) =>
    accessAction(event.target, async () => {
      $('household-sharing-status').textContent = 'Saving household sharing...';
      try {
        const result = await api('household-playlists/' + path, {
          enabled: $('household-sharing-enabled').checked,
        });
        showHouseholdSharing(result);
        if (result.enabled) setTimeout(loadHouseholdSharing, 3000);
      } catch (error) {
        $('household-sharing-status').textContent = error.message;
      }
    });
}
