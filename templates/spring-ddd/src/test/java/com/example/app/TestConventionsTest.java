package com.example.app;

import static com.tngtech.archunit.base.DescribedPredicate.not;
import static com.tngtech.archunit.core.domain.properties.HasModifiers.Predicates.modifier;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noMethods;

import com.tngtech.archunit.base.DescribedPredicate;
import com.tngtech.archunit.core.domain.JavaClass;
import com.tngtech.archunit.core.domain.JavaModifier;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

@AnalyzeClasses(packages = "com.example.app")
class TestConventionsTest {

	@ArchTest
	static final ArchRule unit_tests_hold_only_tests = noMethods()
			.that()
			.areDeclaredInClassesThat()
			.haveSimpleNameEndingWith("Test")
			.and()
			.areDeclaredInClassesThat(not(bootASpringContextOrHoldArchitectureRules()))
			.and(not(modifier(JavaModifier.SYNTHETIC)))
			.should()
			.bePrivate()
			.because("a helper only one unit test can reach is a fixture in the wrong place: the second test needing "
					+ "the value retypes it, and the two drift apart. Move it to the <Type>Fixture beside the type. "
					+ "A test that boots Spring builds calls rather than domain values, and a rule holder's private "
					+ "methods are conditions, so both are out of scope, as is the synthetic method of each lambda. "
					+ "ArchitectureTest leaves test classes out of its import, so this rule would match nothing there");

	private static DescribedPredicate<JavaClass> bootASpringContextOrHoldArchitectureRules() {
		return DescribedPredicate.describe(
				"boot a Spring context or hold architecture rules",
				type -> type.isAnnotatedWith(AnalyzeClasses.class)
						|| type.getAnnotations().stream().anyMatch(annotation -> annotation.getRawType().getSimpleName().endsWith("Test")));
	}
}
