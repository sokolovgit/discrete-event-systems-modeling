import java.awt.geom.Point2D;
import java.io.File;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import ua.stetsenkoinna.graphnet.GraphNetBuilder;
import ua.stetsenkoinna.petriobj.ArcIn;
import ua.stetsenkoinna.petriobj.ArcOut;
import ua.stetsenkoinna.petriobj.PetriNet;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;
import ua.stetsenkoinna.petriobj.StateTime;
import ua.stetsenkoinna.pnml.PnmlGenerator;

/** Опис Петрі-об'єктної моделі: об'єкти і зв'язки спільними позиціями. */
public final class Spec {
    record Obj(String name, PetriNet net, int priority) {}

    final String name;
    final List<Obj> objects = new ArrayList<>();
    final List<int[]> links = new ArrayList<>();

    Spec(String name) {
        this.name = name;
        resetCounters();
    }

    /** Нумерація елементів у PetriObj глобальна; кожна мережа починає її з нуля. */
    static void resetCounters() {
        PetriP.initNext();
        PetriT.initNext();
        ArcIn.initNext();
        ArcOut.initNext();
    }

    int add(String name, Net net) {
        return add(name, net.build(), 0);
    }

    int add(String name, Net net, int priority) {
        return add(name, net.build(), priority);
    }

    int add(String name, PetriNet net) {
        return add(name, net, 0);
    }

    int add(String name, PetriNet net, int priority) {
        objects.add(new Obj(name, net, priority));
        resetCounters();
        return objects.size() - 1;
    }

    void share(int obj, int owner, String place) {
        share(obj, place, owner, place);
    }

    /** Позиція place об'єкта obj стає тією самою позицією, що й ownerPlace об'єкта owner. */
    void share(int obj, String place, int owner, String ownerPlace) {
        links.add(new int[] {obj, placeIndex(obj, place), owner, placeIndex(owner, ownerPlace)});
    }

    int placeIndex(int obj, String place) {
        PetriP[] ps = objects.get(obj).net.getListP();
        for (int i = 0; i < ps.length; i++) if (ps[i].getName().equals(place)) return i;
        throw new IllegalArgumentException(objects.get(obj).name + ": немає позиції " + place);
    }

    PetriObjModel model() {
        ArrayList<PetriSim> list = new ArrayList<>();
        for (Obj o : objects) {
            PetriSim sim = new PetriSim(o.name, o.net, new StateTime());
            sim.setPriority(o.priority);
            list.add(sim);
        }
        PetriObjModel model = new PetriObjModel(name, list);
        for (int[] l : links) model.linkObjectsCombiningPlaces(l[0], l[1], l[2], l[3]);
        model.setIsProtokol(false);
        return model;
    }

    /** Об'єкти і спільні позиції – для схеми структури моделі. */
    void saveStructure(String file) throws java.io.IOException {
        List<String> names = new ArrayList<>();
        for (Obj o : objects) names.add(o.name);
        Map<String, List<String>> shared = new LinkedHashMap<>();
        for (int[] l : links) {
            Obj owner = objects.get(l[2]);
            String key = owner.name + "|" + owner.net.getListP()[l[3]].getName();
            shared.computeIfAbsent(key, k -> new ArrayList<>()).add(objects.get(l[0]).name);
        }
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("objects", names);
        json.put("shared", shared);
        Stats.save(file, json);
    }

    /** Мережа одного класу для редактора; координати елементів задано за іменами. */
    static void exportNet(PetriNet net, Map<String, double[]> layout, File file) throws Exception {
        Map<Integer, Point2D.Double> ps = new HashMap<>(), ts = new HashMap<>();
        for (PetriP p : net.getListP()) ps.put(p.getNumber(), point(layout, p.getName()));
        for (PetriT t : net.getListT()) ts.put(t.getNumber(), point(layout, t.getName()));
        new PnmlGenerator().generate(net, file, GraphNetBuilder.build(net, ps, ts, null, false));
    }

    private static Point2D.Double point(Map<String, double[]> layout, String element) {
        double[] xy = layout.get(element);
        return new Point2D.Double(100 + xy[0], 100 + xy[1]);
    }
}
