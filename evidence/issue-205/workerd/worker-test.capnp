using Workerd = import "/workerd/workerd.capnp";
const config :Workerd.Config = (
  services = [
    (name = "routes", worker = (
      modules = [
        (name = "test.mjs", esModule = embed "test.mjs"),
        (name = "downloads.mjs", esModule = embed "downloads.mjs")
      ],
      compatibilityDate = "2025-12-01",
      globalOutbound = "fixture"
    )),
    (name = "fixture", worker = (
      modules = [(name = "fixture.mjs", esModule = embed "fixture.mjs")],
      compatibilityDate = "2025-12-01"
    ))
  ]
);
