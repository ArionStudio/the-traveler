from lifecycle import *
from created_save_load import load_target,LoadProgress,load_evidence

class CreatedSaveLifecycle(Lifecycle):
    def _load_fixture(self, main, completion_kind):
        if not self.exclusive or self.session.get("state") != "project_open":
            raise LifecycleError("Fixture load requires owned project_open session and desktop lease")
        load_path,load_name=load_target(self)
        self.remote_io(self.runner.sftp.stat, load_path)
        self.capture_window(main)
        controls = self.inspect(main)
        focus_attempted = self.session.get("projectFocusAttempted",False)
        current = self._project_transition_focus(main)
        if (current.get("rect") != main.get("rect") or
                (not focus_attempted and self.session.get("projectFocusAttempted",False))):
            controls = self.inspect(current)
        main = current
        load_point = self.discover_load_button(main, controls)
        load_target(self,refresh=True)
        self.remote_io(self.log.checkpoint)
        self.lines = []
        log_generation = getattr(self.log, "generation", 0)
        progress = LoadProgress(load_name)
        self.session["state"] = "fixture_load_started"
        self.persist()
        self.mutate("click", main, x=load_point[0], y=load_point[1])
        self.open_file(self.file_dialog(SAVE_DIALOG), load_path)
        def loaded(status):
            nonlocal log_generation, progress
            main = owned_main(status["windows"], self.session)
            fresh = self.remote_io(self.log.read)
            generation = getattr(self.log, "generation", 0)
            if generation != log_generation:
                self.lines = []
                log_generation = generation
                progress = LoadProgress(load_name)
            if fresh:
                with (self.directory / "fresh-load.log").open("a") as file:
                    file.write("\n".join(fresh) + "\n")
                self.lines.extend(fresh)
                if progress.update(fresh):
                    self.deadline = min(self.load_hard_deadline, max(self.deadline, time.monotonic() + self.load_idle_seconds))
                    self.record("load-progress", {"stage": progress.stage, "logGeneration": log_generation,
                                                  "remainingSeconds": self.deadline - time.monotonic(),
                                                  "hardRemainingSeconds": self.load_hard_deadline - time.monotonic()})
            return main if main and main.get("enabled") and load_evidence(self.lines,load_name) else None
        main = self.wait(loaded)
        self.session["state"] = "fixture_loaded"
        self.persist()
        result = {"state": "fixture_loaded", "session": self.session, "nativeLoadVerified": True,
                  "readyVerified": ready_evidence(self.lines), "smokeVerified": False,
                  "capture": self.capture_window(main)}
        result.update(loadedSavePath=load_path,createdSaveSelectionSHA256=self.session["createdSaveLoadSHA256"],checkpointRestorationVerified=False,diskDurabilityVerified=False)
        self.record(completion_kind, result)
        return result
