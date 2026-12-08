import { LightningElement } from 'lwc';
import { fmt } from 'c/childCard';
// import x from 'c/commented';
export default class OrderList extends LightningElement {
    load() { return import('c/lazyThing'); }
}
