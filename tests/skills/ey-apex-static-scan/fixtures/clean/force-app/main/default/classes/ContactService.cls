public with sharing class ContactService {
    // a loop that only collects IDs, then one bulk query and one bulk DML
    public static void touch(List<Contact> contacts) {
        Set<Id> ids = new Set<Id>();
        for (Contact c : contacts) {
            ids.add(c.Id); // update c; insert c; (comment, not code)
        }
        List<Contact> rows = [SELECT Id, Name FROM Contact WHERE Id IN :ids WITH USER_MODE];
        update rows;
    }

    public static List<Contact> find(String name) {
        String q = 'SELECT Id FROM Contact WHERE Name = \'' + String.escapeSingleQuotes(name) + '\'';
        return Database.query(q, AccessLevel.USER_MODE);
    }
}
