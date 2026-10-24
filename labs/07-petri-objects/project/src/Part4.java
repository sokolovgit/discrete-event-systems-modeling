import java.io.File;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;

/** П.4: конвеєр з п'яти пристроїв як Петрі-об'єктна модель – прогін для рівнянь станів. */
public class Part4 {
    static double TIME = 20_000;
    static int REPS = 50;
    static final int DEVICES = 5;
    static final double ARRIVAL = 0.25, SERVICE = 1, MOVE = 1, RETURN = 5;

    static String at(int i) {
        return "біля пристрою " + i;
    }

    static Net generator() {
        Net n = new Net("Генератор");
        PetriP gen = n.place("генератор", 1, 40, 80);
        PetriT arrive = n.transition("надходження", ARRIVAL, 150, 80);
        PetriP first = n.place(at(1), 0, 260, 80);
        n.arc(gen, arrive);
        n.arc(arrive, gen);
        n.arc(arrive, first);
        return n;
    }

    /**
     * Пристрій без місць очікування: деталь обробляється, якщо пристрій вільний,
     * інакше їде далі.
     * Від останнього пристрою деталь повертається до першого.
     */
    static Net device(int i) {
        boolean last = i == DEVICES;
        int next = last ? 1 : i + 1;
        Net n = new Net("Пристрій " + i);
        PetriP here = n.place(at(i), 0, 40, 240);
        PetriP free = n.place("пристрій " + i + " вільний", 1, 110, 60);
        // обробка виграє конфлікт у переїзду, тож деталь їде далі,
        // лише коли пристрій зайнятий
        PetriT serve = n.transition("обробка " + i, "exp", SERVICE, 0, 270, 60);
        serve.setPriority(1);
        PetriP done = n.place("оброблено " + i, 0, 430, 60);
        String trip = last ? "переїзд до 1-го" : "переїзд " + i + "→" + next;
        PetriT move = n.transition(trip, last ? RETURN : MOVE, 200, 240);
        PetriP there = n.place(at(next), 0, 360, 240);
        n.arc(here, serve);
        n.arc(free, serve);
        n.arc(serve, free);
        n.arc(serve, done);
        n.arc(here, move);
        n.arc(move, there);
        return n;
    }

    static Spec model() {
        Spec s = new Spec("Конвеєр");
        int gen = s.add("Генератор", generator());
        int[] dev = new int[DEVICES + 1];
        for (int i = 1; i <= DEVICES; i++) dev[i] = s.add("Пристрій " + i, device(i));
        s.share(gen, at(1), dev[1], at(1));
        for (int i = 1; i <= DEVICES; i++) {
            int next = i == DEVICES ? 1 : i + 1;
            s.share(dev[i], dev[next], at(next));
        }
        return s;
    }

    static Map<String, Double> run() {
        PetriObjModel model = model().model();
        model.go(TIME);
        double inSystem = 0, busy = 0, processed = 0, returning = 0;
        Map<String, Double> m = new LinkedHashMap<>();
        for (PetriSim sim : model.getListObj()) {
            for (PetriT t : sim.getNet().getListT()) {
                if (t.getName().startsWith("обробка") || t.getName().startsWith("переїзд")) inSystem += t.getMean();
                if (t.getName().equals("переїзд до 1-го")) returning = t.getMean();
                if (t.getName().startsWith("обробка")) {
                    busy += t.getMean();
                    m.put("load" + t.getName().substring(8), t.getMean());
                }
            }
            for (PetriP p : sim.getNet().getListP()) {
                if (p.getName().startsWith("оброблено")) processed += p.getMark();
            }
        }
        double rate = 1 / ARRIVAL;
        m.put("busy", busy);
        m.put("in_system", inSystem);
        // деталі не розрізняються, тож час перебування – за формулою Літтла
        m.put("time_in_system", inSystem / rate);
        m.put("returns_per_part", returning / RETURN / rate);
        m.put("processed", processed / TIME);
        return m;
    }

    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ROOT);
        if (args.length == 2) {
            TIME = Double.parseDouble(args[0]);
            REPS = Integer.parseInt(args[1]);
        }
        var est = Stats.replicate(REPS, Part4::run);
        System.out.printf("Конвеєр: %d прогонів по %.0f хв%n%n", REPS, TIME);
        Map<String, String> labels = new LinkedHashMap<>();
        labels.put("time_in_system", "час перебування деталі, хв");
        labels.put("in_system", "деталей у системі");
        labels.put("busy", "зайнятих пристроїв");
        for (int i = 1; i <= DEVICES; i++) labels.put("load" + i, "завантаження пристрою " + i);
        labels.put("returns_per_part", "повернень на деталь");
        labels.put("processed", "оброблено за хвилину");
        labels.forEach((k, label) -> System.out.printf("%-30s %s%n", label, est.get(k).show("%.3f")));

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("time", TIME);
        json.put("reps", REPS);
        json.put("model", est);
        Stats.save("part4.json", json);
        model().saveStructure("part4_structure.json");
        Spec.resetCounters();
        generator().export(new File("out/part4_class_generator.pnml"));
        Spec.resetCounters();
        device(1).export(new File("out/part4_class_device.pnml"));
    }
}
