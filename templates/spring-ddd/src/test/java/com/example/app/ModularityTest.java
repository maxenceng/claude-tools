package com.example.app;

import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;
import org.springframework.modulith.docs.Documenter;

class ModularityTest {

	static final ApplicationModules modules = ApplicationModules.of(Application.class);

	@Test
	void shouldRespectBoundedContextBoundaries() {
		modules.verify();
	}

	@Test
	void shouldGenerateArchitectureDocumentation() {
		new Documenter(modules)
				.writeModulesAsPlantUml()
				.writeIndividualModulesAsPlantUml()
				.writeModuleCanvases();
	}
}
