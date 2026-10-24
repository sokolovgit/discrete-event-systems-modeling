import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.stream.Collectors;
import ua.stetsenkoinna.petriobj.ArcIn;
import ua.stetsenkoinna.petriobj.ArcOut;
import ua.stetsenkoinna.petriobj.FiringPhase;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;

/**
 * Покроковий прогін Петрі-об'єктної моделі конвеєра і перевірка фундаментальних рівнянь.
 * Кроки ті самі, що й у PetriObjModel.go: t_n = min τ_N, вибір об'єкта серед конфліктних,
 * для нього D⁺, потім (D⁻)^m для всіх об'єктів. Аргументи: скільки перших подій
 * надрукувати і скільки подій прогнати; наприкінці перевіряються μ(t_n) = μ(t_0) + a·γ(t_n)
 * та η = −v + v_0 + γ.
 */
public class TraceModel {
    public static void main(String[] args) {
        Locale.setDefault(Locale.ROOT);
        int shown = Integer.parseInt(args[0]);
        int events = Integer.parseInt(args[1]);
        PetriObjModel model = Part4.model().model();
        model.setSimulationTime(1e9);
        model.setCurrentTime(0);
        List<PetriSim> objs = new ArrayList<>(model.getListObj());

        Map<PetriT, Integer> gamma = new IdentityHashMap<>(), eta = new IdentityHashMap<>();
        List<String> log = new ArrayList<>();
        for (PetriSim sim : objs) {
            sim.setFiringListener((phase, t, time) -> {
                if (phase == FiringPhase.AFTER_ACT_IN) {
                    gamma.merge(t, 1, Integer::sum);
                    double out = t.getTimeOut().get(t.getTimeOut().size() - 1);
                    log.add(String.format("вхід у «%s», затримка %.4f", t.getName(), out - time));
                } else if (phase == FiringPhase.AFTER_ACT_OUT) {
                    eta.merge(t, 1, Integer::sum);
                    log.add(String.format("вихід з «%s»", t.getName()));
                }
            });
        }
        Map<PetriP, Integer> mu0 = extendedMarking(objs);
        Map<PetriT, Integer> v0 = buffers(objs);

        objs.sort(PetriSim.getComparatorByPriority());
        for (PetriSim e : objs) e.input();
        if (shown > 0) print("S(t1) = (D⁻)^m S(t0)", 0, objs, log);

        Random r = new Random();
        for (int n = 1; n <= events; n++) {
            double min = objs.stream().mapToDouble(PetriSim::getTimeMin).min().getAsDouble();
            model.setCurrentTime(min);
            List<PetriSim> conflict = objs.stream()
                .filter(s -> s.getTimeMin() == min).collect(Collectors.toList());
            conflict.sort(PetriSim.getComparatorByPriority());
            int best = conflict.get(0).getPriority();
            int top = (int) conflict.stream().filter(s -> s.getPriority() == best).count();
            PetriSim chosen = conflict.get(r.nextInt(top));
            String names = conflict.stream().map(PetriSim::getName)
                .collect(Collectors.joining(", "));
            chosen.doT();
            chosen.output();
            if (n <= shown) {
                String title = "подія %d: конфліктні об'єкти {%s}, обрано «%s»; S⁺ = D⁺(S)";
                print(String.format(title, n, names, chosen.getName()), min, objs, log);
            }
            Collections.shuffle(objs);
            objs.sort(PetriSim.getComparatorByPriority());
            for (PetriSim e : objs) e.input();
            if (n <= shown) {
                print(String.format("подія %d: S = (D⁻)^m(S⁺)", n), min, objs, log);
            }
            log.clear();
        }

        objs.sort(PetriSim.getComparatorByIndex());
        Map<PetriP, Integer> mu = extendedMarking(objs);
        Map<PetriT, Integer> v = buffers(objs);
        Map<PetriP, Integer> change = new IdentityHashMap<>();
        for (PetriSim sim : objs) {
            PetriP[] ps = sim.getNet().getListP();
            PetriT[] ts = sim.getNet().getListT();
            for (ArcOut a : sim.getNet().getArcOut()) {
                change.merge(ps[a.getNumP()], a.getQuantity() * gamma.getOrDefault(ts[a.getNumT()], 0), Integer::sum);
            }
            for (ArcIn a : sim.getNet().getArcIn()) {
                if (a.getIsInf()) continue;
                change.merge(ps[a.getNumP()], -a.getQuantity() * gamma.getOrDefault(ts[a.getNumT()], 0), Integer::sum);
            }
        }
        System.out.printf("%nПеревірка після %d подій, t = %.4f%n", events, model.getCurrentTime());
        String head = String.format("%-20s %5s %5s %6s %4s", "позиція", "μ(t0)", "μ(tn)", "(aγ)_P", "");
        System.out.println(head + "   " + head);
        boolean ok = true;
        List<String> cells = new ArrayList<>();
        for (PetriP p : mu.keySet()) {
            int lhs = mu.get(p) - mu0.get(p), rhs = change.getOrDefault(p, 0);
            ok &= lhs == rhs;
            cells.add(String.format("%-20s %5d %5d %6d %4s", p.getName(), mu0.get(p), mu.get(p), rhs,
                lhs == rhs ? "так" : "НІ"));
        }
        for (int i = 0; i < cells.size(); i += 2) {
            System.out.println(cells.get(i) + (i + 1 < cells.size() ? "   " + cells.get(i + 1) : ""));
        }
        System.out.printf("%n%-20s %6s %6s %6s %6s %4s%n", "перехід", "γ", "η", "v(t0)", "v(tn)", "");
        for (PetriT t : v.keySet()) {
            int g = gamma.getOrDefault(t, 0), e = eta.getOrDefault(t, 0);
            boolean eq = e == -v.get(t) + v0.get(t) + g;
            ok &= eq;
            System.out.printf("%-20s %6d %6d %6d %6d %4s%n", t.getName(), g, e, v0.get(t), v.get(t), eq ? "так" : "НІ");
        }
        System.out.println(ok ? "\nрівняння виконуються для всіх позицій і переходів" : "\nрівняння НЕ виконуються");
    }

    /** μ = M + a⁺·v: маркери в позиціях плюс ті, що вийдуть з активних каналів переходів. */
    static Map<PetriP, Integer> extendedMarking(List<PetriSim> objs) {
        Map<PetriP, Integer> mu = new LinkedHashMap<>();
        for (PetriSim sim : objs) {
            for (PetriP p : sim.getNet().getListP()) mu.putIfAbsent(p, p.getMark());
        }
        for (PetriSim sim : objs) {
            PetriP[] ps = sim.getNet().getListP();
            PetriT[] ts = sim.getNet().getListT();
            for (ArcOut a : sim.getNet().getArcOut()) {
                mu.merge(ps[a.getNumP()], a.getQuantity() * ts[a.getNumT()].getBuffer(), Integer::sum);
            }
        }
        return mu;
    }

    static Map<PetriT, Integer> buffers(List<PetriSim> objs) {
        Map<PetriT, Integer> v = new LinkedHashMap<>();
        for (PetriSim sim : objs) {
            for (PetriT t : sim.getNet().getListT()) v.put(t, t.getBuffer());
        }
        return v;
    }

    static void print(String title, double time, List<PetriSim> objs, List<String> log) {
        System.out.printf("%n%s, t = %.4f%n", title, time);
        for (String line : log) System.out.println("    " + line);
        List<PetriSim> ordered = new ArrayList<>(objs);
        ordered.sort(PetriSim.getComparatorByIndex());
        for (PetriSim sim : ordered) {
            String m = java.util.Arrays.stream(sim.getNet().getListP())
                .map(p -> p.getName() + "=" + p.getMark()).collect(Collectors.joining(", "));
            String e = java.util.Arrays.stream(sim.getNet().getListT())
                .map(t -> t.getName() + "=" + (t.getBuffer() == 0 ? "{∞}" : t.getTimeOut().stream()
                    .map(x -> String.format("%.4f", x)).collect(Collectors.joining(", ", "{", "}"))))
                .collect(Collectors.joining(", "));
            System.out.printf("  %-11s M: %s%n  %-11s E: %s%n", sim.getName(), m, "", e);
        }
        log.clear();
    }
}
