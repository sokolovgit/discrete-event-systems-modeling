import java.io.File;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;

/** П.2: роботизована виробнича система, два способи закріплення роботів. */
public class Part2 {
    static double TIME = 100_000;
    static int REPS = 20;
    static final int SLOTS = 3;
    static final double GRAB = 8, GRAB_DEV = 1;
    static final Map<String, Integer> POS = Map.of("П", 0, "В1", 6, "В2", 13, "С", 18);
    static final String[] PARKING = {"В1", "В2", "С"};

    static double distance(String a, String b) {
        return Math.abs(POS.get(a) - POS.get(b));
    }

    static String partAt(String where) {
        return where.equals("С") ? "склад" : where.equals("П") ? "деталі в П" : "деталь на " + where;
    }

    static String ready(String where) {
        return where.equals("П") ? "деталі в П" : "оброблена на " + where;
    }

    static Net arrivals() {
        Net n = new Net("Надходження");
        PetriP gen = n.place("генератор", 1, 45, 75);
        PetriT t = n.transition("надходження", "exp", 40, 0, 140, 75);
        PetriP queue = n.place("деталі в П", 0, 235, 75);
        n.arc(gen, t);
        n.arc(t, gen);
        n.arc(t, queue);
        return n;
    }

    /** Верстат на три деталі: місце займає робот, що везе деталь, і звільняє той, що її забрав. */
    static Net machine(String name, String dist, double mean, double dev) {
        Net n = new Net("Верстат " + name);
        PetriP on = n.place("деталь на " + name, 0, 45, 80);
        PetriT work = n.transition("обробка " + name, dist, mean, dev, 150, 80);
        PetriP done = n.place("оброблена на " + name, 0, 255, 80);
        n.place("вільні місця " + name, SLOTS, 45, 200);
        n.arc(on, work);
        n.arc(work, done);
        return n;
    }

    /** Варіант 1: робот закріплений за шляхом src → dst, назад – холостим ходом. */
    static Net robot(int k, String src, String dst) {
        double d = distance(src, dst);
        Net n = new Net("Робот " + k);
        PetriP waiting = n.place(ready(src), 0, 60, 100);
        PetriT grab = n.transition("захоплення", "unif", GRAB, GRAB_DEV, 170, 100);
        PetriP loaded = n.place("робот везе", 0, 280, 100);
        PetriT carry = n.transition("доставка", "unif", d + GRAB, GRAB_DEV, 420, 100);
        PetriP target = n.place(partAt(dst), 0, 530, 100);
        PetriP free = n.place("робот вільний", 1, 60, 240);
        PetriT idle = n.transition("холостий хід", d, 190, 240);
        PetriP back = n.place("робот повертається", 0, 320, 240);
        n.arc(waiting, grab);
        n.arc(free, grab);
        n.arc(grab, loaded);
        n.arc(loaded, carry);
        n.arc(carry, target);
        n.arc(carry, back);
        n.arc(back, idle);
        n.arc(idle, free);
        if (!dst.equals("С")) n.arc(n.place("вільні місця " + dst, 0, -70, 240), grab);
        if (!src.equals("П")) n.arc(grab, n.place("вільні місця " + src, 0, 280, -10));
        return n;
    }

    /**
     * Варіант 2: переміщення src → dst виконує будь-який вільний робот. Роботи – маркери в спільних
     * позиціях «робот біля X», місце на верстаті бронює заявка, щойно деталь готова.
     */
    static Net transfer(int k, String src, String dst) {
        Net n = new Net("Переміщення " + k);
        PetriP part = n.place(ready(src), 0, 60, 200);
        PetriT order = n.transition("заявка", 0, 160, 200);
        PetriP waiting = n.place("чекає робота", 0, 260, 200);
        PetriP coming = n.place("робот їде", 0, 780, 200);
        PetriT grab = n.transition("захоплення", "unif", GRAB, GRAB_DEV, 880, 200);
        PetriP loaded = n.place("робот везе", 0, 1020, 200);
        double d = distance(src, dst);
        PetriT carry = n.transition("доставка", "unif", d + GRAB, GRAB_DEV, 1120, 200);
        PetriP target = n.place(partAt(dst), 0, 1220, 200);
        n.arc(part, order);
        n.arc(order, waiting);
        if (!dst.equals("С")) n.arc(n.place("вільні місця " + dst, 0, 40, 330), order);
        // стоянка пункту, куди переміщення привозить робота, – нижня:
        // дуга від доставки до неї тоді не перетинає решту мережі
        List<String> parking = new java.util.ArrayList<>(List.of(PARKING));
        parking.remove(dst);
        parking.add(dst);
        double[][] spot = {{520, -40}, {540, 130}, {350, 500}};
        for (int i = 0; i < parking.size(); i++) {
            String where = parking.get(i);
            double toSrc = distance(where, src);
            int mark = where.equals(dst) ? 1 : 0;
            PetriP parked = n.place("робот біля " + where, mark, spot[i][0], spot[i][1]);
            // чим ближчий вільний робот, тим вищий пріоритет його виклику
            PetriT call = n.transition("виклик з " + where, toSrc, 440, 20 + 180 * i);
            call.setPriority((int) (100 - toSrc));
            n.arc(waiting, call);
            n.arc(parked, call);
            n.arc(call, coming);
            if (where.equals(dst)) n.arc(carry, parked);
        }
        n.arc(coming, grab);
        n.arc(grab, loaded);
        if (!src.equals("П")) n.arc(grab, n.place("вільні місця " + src, 0, 990, 110));
        n.arc(loaded, carry);
        n.arc(carry, target);
        return n;
    }

    static Spec variant(int v) {
        Spec s = new Spec("Роботи, варіант " + v);
        int gen = s.add("Надходження", arrivals());
        int m1 = s.add("Верстат В1", machine("В1", "norm", 60, 10));
        int m2 = s.add("Верстат В2", machine("В2", "exp", 100, 0));
        String[][] routes = {{"П", "В1"}, {"В1", "В2"}, {"В2", "С"}};
        int[] owner = new int[routes.length];
        for (int k = 0; k < routes.length; k++) {
            String src = routes[k][0], dst = routes[k][1];
            owner[k] = v == 1
                ? s.add("Робот " + (k + 1), robot(k + 1, src, dst))
                : s.add("Переміщення " + (k + 1), transfer(k + 1, src, dst));
            int from = src.equals("П") ? gen : src.equals("В1") ? m1 : m2;
            s.share(owner[k], from, ready(src));
            if (!dst.equals("С")) {
                int m = dst.equals("В1") ? m1 : m2;
                s.share(owner[k], m, partAt(dst));
                s.share(owner[k], m, "вільні місця " + dst);
            }
            if (!src.equals("П")) s.share(owner[k], from, "вільні місця " + src);
        }
        if (v == 2) {
            // позицію «робот біля X» тримає переміщення, яке привозить робота до X
            for (int k = 0; k < routes.length; k++) {
                for (int j = 0; j < routes.length; j++) {
                    if (j != k) s.share(owner[k], owner[j], "робот біля " + PARKING[j]);
                }
            }
        }
        return s;
    }

    static Map<String, Double> run(int v) {
        PetriObjModel model = variant(v).model();
        model.go(TIME);
        Map<String, PetriP> places = new LinkedHashMap<>();
        double robotsBusy = 0, idle = 0, work1 = 0, work2 = 0;
        // спільна позиція є в кількох об'єктах, але статистику веде лише об'єкт-власник,
        // тож беремо перше входження за порядком об'єктів: власники додані раніше
        for (PetriSim sim : model.getListObj()) {
            for (PetriP p : sim.getListPositionsForStatistica()) places.putIfAbsent(p.getName(), p);
            boolean transport = sim.getName().startsWith("Робот") || sim.getName().startsWith("Переміщення");
            for (PetriT t : sim.getNet().getListT()) {
                if (t.getName().equals("обробка В1")) work1 = t.getMean();
                if (t.getName().equals("обробка В2")) work2 = t.getMean();
                if (!transport || t.getName().equals("заявка")) continue;
                robotsBusy += t.getMean();
                if (t.getName().startsWith("холостий") || t.getName().startsWith("виклик")) idle += t.getMean();
            }
        }
        double stored = places.get("склад").getMark();
        Map<String, Double> m = new LinkedHashMap<>();
        m.put("throughput", stored / TIME * 3600);
        m.put("arrived", (stored + places.get("деталі в П").getMark()) / TIME * 3600);
        m.put("queue", places.get("деталі в П").getMean());
        m.put("machine1_busy", work1 / SLOTS);
        m.put("machine1_held", 1 - places.get("вільні місця В1").getMean() / SLOTS);
        m.put("machine2_busy", work2 / SLOTS);
        m.put("machine2_held", 1 - places.get("вільні місця В2").getMean() / SLOTS);
        m.put("robots_busy", robotsBusy / 3);
        m.put("idle_per_part", idle * TIME / stored);
        return m;
    }

    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ROOT);
        if (args.length == 2) {
            TIME = Double.parseDouble(args[0]);
            REPS = Integer.parseInt(args[1]);
        }
        Map<String, String> labels = new LinkedHashMap<>();
        labels.put("throughput", "пропускна здатність, дет./год");
        labels.put("arrived", "надійшло, дет./год");
        labels.put("queue", "середня черга в пункті прибуття");
        labels.put("machine1_busy", "В1: частка місць в обробці");
        labels.put("machine1_held", "В1: частка зайнятих місць");
        labels.put("machine2_busy", "В2: частка місць в обробці");
        labels.put("machine2_held", "В2: частка зайнятих місць");
        labels.put("robots_busy", "роботи: завантаження");
        labels.put("idle_per_part", "холостий хід на деталь, с");

        var v1 = Stats.replicate(REPS, () -> run(1));
        var v2 = Stats.replicate(REPS, () -> run(2));
        System.out.printf("Роботи: %d прогонів по %.0f с%n%n", REPS, TIME);
        System.out.printf("%-34s %20s %20s%n", "", "варіант 1", "варіант 2");
        for (var e : labels.entrySet()) {
            System.out.printf("%-34s %20s %20s%n", e.getValue(),
                v1.get(e.getKey()).show("%.3f"), v2.get(e.getKey()).show("%.3f"));
        }
        var t1 = v1.get("throughput");
        var t2 = v2.get("throughput");
        // прогони варіантів незалежні, тож дисперсії різниці додаються
        var diff = new Stats.Estimate(t1.mean() - t2.mean(), Math.hypot(t1.half(), t2.half()));
        System.out.printf("%nрізниця пропускної здатності 1 − 2: %s дет./год%n", diff.show("%.2f"));

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("time", TIME);
        json.put("reps", REPS);
        json.put("variant1", v1);
        json.put("variant2", v2);
        json.put("diff", diff);
        Stats.save("part2.json", json);
        for (int v : List.of(1, 2)) {
            variant(v).saveStructure("part2_structure_v" + v + ".json");
        }
        Spec.resetCounters();
        arrivals().export(new File("out/part2_class_arrivals.pnml"));
        Spec.resetCounters();
        machine("В1", "norm", 60, 10).export(new File("out/part2_class_machine.pnml"));
        Spec.resetCounters();
        robot(2, "В1", "В2").export(new File("out/part2_class_robot.pnml"));
        Spec.resetCounters();
        transfer(2, "В1", "В2").export(new File("out/part2_class_transfer.pnml"));
    }
}
