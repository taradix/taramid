import Keycloak from 'keycloak-js';

export const keycloak = new Keycloak({
  url: `${window.location.origin}/auth`,
  realm: 'taram',
  clientId: 'taramid-frontend',
});

export const initKeycloak = () => {
  return keycloak.init({
    onLoad: 'check-sso',
    silentCheckSsoRedirectUri: window.location.origin + '/silent-check-sso.html',
    pkceMethod: 'S256',
  });
};

export const login = () => keycloak.login();
export const logout = () => keycloak.logout();
export const getToken = () => keycloak.token;
export const isAuthenticated = () => keycloak.authenticated;
export const updateToken = (minValidity = 5) => keycloak.updateToken(minValidity);
export const hasRole = (role: string) => keycloak.hasRealmRole(role); export const getUserName = () => keycloak.tokenParsed?.name ?? keycloak.tokenParsed?.email;
export const resetPasswordUrl = () =>
  `${window.location.origin}/auth/realms/taram/login-actions/reset-credentials?client_id=taramid-frontend`;
