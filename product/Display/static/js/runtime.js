const ReactGlobal = window.React;
const htmGlobal = window.htm;
const reactDomGlobal = window.ReactDOM;

if (!ReactGlobal) {
  throw new Error("React is not available on window.React.");
}

if (!htmGlobal) {
  throw new Error("HTM is not available on window.htm.");
}

if (!reactDomGlobal) {
  throw new Error("ReactDOM is not available on window.ReactDOM.");
}

const { useEffect, useState } = ReactGlobal;
const html = htmGlobal.bind(ReactGlobal.createElement);
const scheduleUpdate = ReactGlobal.startTransition || ((callback) => callback());

export { ReactGlobal as React, reactDomGlobal as ReactDOM, useEffect, useState, html, scheduleUpdate };
