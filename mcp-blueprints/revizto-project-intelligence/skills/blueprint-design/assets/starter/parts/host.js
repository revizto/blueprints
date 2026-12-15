const LS_NS = "@@NS@@";
const BUILD = {stamp:"@@STAMP@@", version:"@@VERSION@@", tcsVersion:"@@TCS@@"};
const CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/];
const APP_TOOLS = @@APP_TOOLS@@;
const CONN_TOOLS = ["list_accounts","list_licenses","list_projects"].concat(APP_TOOLS, []);
const CONN_HOST = {
  ns: LS_NS,
  appName: @@APP_NAME_JSON@@,
  build: BUILD,
  connectors: CONNECTORS,
  tools: CONN_TOOLS,
  readOnly: true,
  regionNames: {
    "ap-southeast-2": "ANZ / APAC (Sydney)",
    "ap-southeast-1": "Southeast Asia (Singapore)",
    "ali-me-central-1": "KSA (Riyadh)",
    "me-central-1": "UAE (Frankfurt)",
    "us-east-1": "North America (USA)",
    "virginia": "North America (USA)",
    "canada": "Canada",
    "eu-west-1": "Europe (Ireland)",
    "ireland": "Europe (Ireland)",
    "london": "United Kingdom",
    "frankfurt": "UAE (Frankfurt)",
    "saopaulo": "South America (Brazil)",
    "singapore": "Southeast Asia (Singapore)",
    "sydney": "ANZ (Australia)",
    "tokyo": "Japan",
    "ksa": "KSA",
    "zurich": "Switzerland"
  },
  argContract: @@ARG_CONTRACT@@,
  meaningArgs: @@MEANING_ARGS@@,
  dom: {
    hostMeta:"cowork-artifact-meta",
    connCard:"connCard", connBtn:"connBtn", connDot:"connDot", connBtnTxt:"connBtnTxt",
    connMsg:"connMsg", pacePill:"pacePill", connI:"connI",
    selLic:"selLic", selProj:"selProj", prjArchTgl:"prjArchTgl", prjArchLbl:"prjArchLbl",
    licWrap:"licWrap", prjTrunc:"prjTrunc",
    modalRoot:"confirmModal", modalCard:"confirmCard",
    tcsScrim:"tcsScrim", tcsCard:"tcsCard", tcsBody:"tcsBody", tcsFoot:"tcsFoot",
    tcsSumm:"tcsSumm", tcsCfgNote:"tcsCfgNote"
  },
  hooks: {
    resetDerived: function () {
      try { if (typeof readInvalidate === "function") readInvalidate(); } catch (e) {}
      try { if (typeof blankData === "function") blankData(); } catch (e) { try { console.warn("[BP] resetDerived", e); } catch (_) {} }
    },
    onConnectionChange: function (prefix) {
      try { syncFootBuild(); } catch (e) {}
      try { syncReadBtn(); } catch (e) {}
    },
    onLicenceChange: function () {
      try { syncReadBtn(); } catch (e) {}
    },
    onProjectChange: function () {
      try { starterOnProjectChange(); } catch (e) { try { console.warn("[BP] onProjectChange", e); } catch (_) {} }
    },
    onLicenceStates: function () {
      try { CONN_CHROME.onLicenceStates(); } catch (e) {}
    },
    onProjectsLoaded: function (info) {
      try { CONN_CHROME.onProjectsLoaded(info); } catch (e) {}
      try { syncReadBtn(); } catch (e) {}
    },
    onProjectsFailed: function (kind) {
      try { CONN_CHROME.onProjectsFailed(kind); } catch (e) {}
      try { syncReadBtn(); } catch (e) {}
    },
    relockReadOnly: null,
    dropStagedJob: null,
    jobActive: function () { return false; },
    afterConsent: function () {
      try { syncFootBuild(); } catch (e) {}
      try { Tour.maybeAutoStart(); } catch (e) {}
    }
  }
};
if (typeof globalThis !== "undefined") globalThis.CONN_HOST = CONN_HOST;
